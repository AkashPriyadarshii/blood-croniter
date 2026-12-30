import { readFile } from "node:fs/promises";

const MAX_EPOCH = 9223372036728545347n; // (2^63 - 1) - 126230460

const BUILD_HINT =
  "croniter.wasm has not been built yet. Compile it with:\n" +
  "  blood build croniter --release --target wasm32-unknown-unknown --emit cdylib -o croniter.wasm";

const ALLOC_HINT =
  "Loaded WASM module does not export blood_alloc/blood_free. " +
  "Refusing to write to a hardcoded linear memory offset; rebuild croniter.wasm with an exported guest allocator.";

function validateEpoch(baseEpoch) {
  let value;
  if (typeof baseEpoch === "bigint") {
    value = baseEpoch;
  } else if (typeof baseEpoch === "number" && Number.isSafeInteger(baseEpoch)) {
    value = BigInt(baseEpoch);
  } else {
    throw new TypeError(`baseEpoch must be a safe integer or bigint, got ${typeof baseEpoch}`);
  }
  if (value < 0n || value > MAX_EPOCH) {
    throw new RangeError(`baseEpoch must be in [0, ${MAX_EPOCH}], got ${value}`);
  }
  return value;
}

/**
 * Node-only loader (uses `node:fs/promises` for file paths) for the compiled
 * Blood croniter WebAssembly module.
 *
 * Requires exported symbols: `memory`, `blood_alloc`, `blood_free`,
 * `cron_is_valid`, `cron_next`, and `cron_prev`.
 *
 * @param {string | URL | Uint8Array | ArrayBuffer} source
 * @param {WebAssembly.Imports} [imports]
 */
export async function loadCroniter(source = "./croniter.wasm", imports = {}) {
  let bytes;
  if (source instanceof Uint8Array || source instanceof ArrayBuffer) {
    bytes = source;
  } else {
    try {
      bytes = await readFile(source);
    } catch (err) {
      throw new Error(`${BUILD_HINT}\n(failed to read ${String(source)}: ${err.message})`);
    }
  }

  const { instance } = await WebAssembly.instantiate(bytes, imports);
  const {
    memory,
    __wasm_call_ctors,
    blood_alloc,
    blood_free,
    cron_is_valid,
    cron_next,
    cron_prev,
  } = instance.exports;
  if (!memory || !cron_is_valid || !cron_next || !cron_prev) {
    throw new Error(
      "Loaded WASM module is missing required exports (memory, cron_is_valid, cron_next, cron_prev)."
    );
  }
  if (typeof blood_alloc !== "function" || typeof blood_free !== "function") {
    throw new Error(ALLOC_HINT);
  }
  if (typeof __wasm_call_ctors === "function") {
    __wasm_call_ctors();
  }

  const encoder = new TextEncoder();
  const decoder = new TextDecoder();

  function allocBytes(size) {
    const ptr = blood_alloc(size, 16) >>> 0;
    if (ptr === 0 || ptr + size > memory.buffer.byteLength) {
      throw new Error(
        `WASM allocation out of bounds (ptr=${ptr}, size=${size}, memory=${memory.buffer.byteLength}).`
      );
    }
    return ptr;
  }

  let retired = false;

  function ensureActive() {
    if (retired) {
      throw new Error("Blood WASM instance was retired after a trap; recreate it with loadCroniter().");
    }
  }

  function checkTrap() {
    if (typeof instance.exports.blood_last_trap_code === "function") {
      const code = Number(instance.exports.blood_last_trap_code());
      if (code !== 0) {
        retired = true;
        throw new Error(`Blood WASM trap code ${code}`);
      }
      return;
    }
    if (typeof instance.exports.__blood_last_trap_ptr === "function") {
      const trapPtr = instance.exports.__blood_last_trap_ptr() >>> 0;
      if (trapPtr > 0 && trapPtr + 4 <= memory.buffer.byteLength) {
        const code = new DataView(memory.buffer).getInt32(trapPtr, true);
        if (code !== 0) {
          retired = true;
          throw new Error(`Blood WASM trap code ${code}`);
        }
      }
    }
  }

  function decodeEpoch(ptr, rc, outLen, expr, returnBigInt) {
    if (!Number.isInteger(rc) || rc < 1 || rc > outLen) {
      throw new Error(`cron returned out-of-range length ${rc} (max ${outLen}) for ${JSON.stringify(expr)}`);
    }
    if (ptr + rc > memory.buffer.byteLength) {
      throw new Error(`cron output slice out of WASM memory bounds for ${JSON.stringify(expr)}`);
    }
    const slice = new Uint8Array(memory.buffer, ptr, rc);
    for (let i = 0; i < slice.length; i += 1) {
      if (slice[i] < 48 || slice[i] > 57) {
        throw new Error(`cron returned non-numeric output for ${JSON.stringify(expr)}`);
      }
    }
    const text = decoder.decode(slice);
    const value = BigInt(text);
    if (returnBigInt || value > BigInt(Number.MAX_SAFE_INTEGER)) {
      return value;
    }
    return Number(value);
  }

  function withExpr(expr, returnBigInt, fn) {
    ensureActive();
    if (typeof expr !== "string") {
      throw new TypeError(`cron expression must be string, got ${typeof expr}`);
    }
    const encoded = encoder.encode(expr);
    const outLen = 32;
    const exprPtr = allocBytes(Math.max(1, encoded.length));
    let outPtr = 0;
    let trapped = false;
    try {
      outPtr = allocBytes(outLen);
      new Uint8Array(memory.buffer).set(encoded, exprPtr);
      let rc;
      try {
        rc = fn(exprPtr, encoded.length, outPtr, outLen);
        checkTrap();
      } catch (err) {
        if (err instanceof WebAssembly.RuntimeError || retired) {
          trapped = true;
          retired = true;
        }
        throw err;
      }
      return decodeEpoch(outPtr, rc, outLen, expr, returnBigInt);
    } finally {
      // Blood v0.0.27 retires freestanding wasm32 instances on trap; calling blood_free would re-trap.
      if (!trapped) {
        if (outPtr > 0) {
          blood_free(outPtr, outLen);
        }
        blood_free(exprPtr, Math.max(1, encoded.length));
      }
    }
  }

  return {
    exports: instance.exports,
    isValid(expr) {
      ensureActive();
      if (typeof expr !== "string") {
        throw new TypeError(`cron expression must be string, got ${typeof expr}`);
      }
      const encoded = encoder.encode(expr);
      const allocSize = Math.max(1, encoded.length);
      const exprPtr = allocBytes(allocSize);
      let trapped = false;
      try {
        if (exprPtr + encoded.length > memory.buffer.byteLength) {
          throw new Error("WASM linear memory is too small for expression.");
        }
        new Uint8Array(memory.buffer).set(encoded, exprPtr);
        let rc;
        try {
          rc = cron_is_valid(exprPtr, encoded.length);
          checkTrap();
        } catch (err) {
          if (err instanceof WebAssembly.RuntimeError || retired) {
            trapped = true;
            retired = true;
          }
          throw err;
        }
        return rc === 1;
      } finally {
        if (!trapped) {
          blood_free(exprPtr, allocSize);
        }
      }
    },
    next(expr, baseEpoch) {
      const epoch = validateEpoch(baseEpoch);
      const wantBigInt = typeof baseEpoch === "bigint";
      return withExpr(expr, wantBigInt, (ep, el, op, ol) => {
        const rc = cron_next(ep, el, epoch, op, ol);
        if (rc < 0) {
          throw new Error(`cron_next failed with code ${rc} for ${JSON.stringify(expr)}`);
        }
        return rc;
      });
    },
    prev(expr, baseEpoch) {
      const epoch = validateEpoch(baseEpoch);
      const wantBigInt = typeof baseEpoch === "bigint";
      return withExpr(expr, wantBigInt, (ep, el, op, ol) => {
        const rc = cron_prev(ep, el, epoch, op, ol);
        if (rc < 0) {
          throw new Error(`cron_prev failed with code ${rc} for ${JSON.stringify(expr)}`);
        }
        return rc;
      });
    },
  };
}
