import { readFile } from "node:fs/promises";

const BUILD_HINT =
  "croniter.wasm has not been built yet. Compile it with:\n" +
  "  blood build croniter --release --target wasm32-unknown-unknown --emit cdylib -o croniter.wasm";

/**
 * Load the compiled Blood croniter WebAssembly module.
 * Expects a real `croniter.wasm` artifact exporting `memory`,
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
  const { memory, cron_is_valid, cron_next, cron_prev } = instance.exports;
  if (!memory || !cron_is_valid || !cron_next || !cron_prev) {
    throw new Error(
      "Loaded WASM module is missing required exports (memory, cron_is_valid, cron_next, cron_prev)."
    );
  }

  const encoder = new TextEncoder();
  const decoder = new TextDecoder();

  function withExpr(expr, fn) {
    const encoded = encoder.encode(expr);
    const outLen = 32;
    const view = new Uint8Array(memory.buffer);
    // Reserve slice region starting at offset 64 to avoid clobbering offset 0.
    const exprPtr = 64;
    const outPtr = exprPtr + encoded.length + 8;
    if (outPtr + outLen > view.length) {
      throw new Error("WASM linear memory is too small for expression and output buffer.");
    }
    view.set(encoded, exprPtr);
    const rc = fn(exprPtr, encoded.length, outPtr, outLen);
    return { rc, outPtr };
  }

  return {
    exports: instance.exports,
    isValid(expr) {
      const encoded = encoder.encode(expr);
      const exprPtr = 64;
      const view = new Uint8Array(memory.buffer);
      view.set(encoded, exprPtr);
      return cron_is_valid(exprPtr, encoded.length) === 1;
    },
    next(expr, baseEpoch) {
      const { rc, outPtr } = withExpr(expr, (ep, el, op, ol) =>
        cron_next(ep, el, BigInt(baseEpoch), op, ol)
      );
      if (rc < 0) {
        throw new Error(`cron_next failed with code ${rc} for ${JSON.stringify(expr)}`);
      }
      return Number(decoder.decode(new Uint8Array(memory.buffer, outPtr, rc)));
    },
    prev(expr, baseEpoch) {
      const { rc, outPtr } = withExpr(expr, (ep, el, op, ol) =>
        cron_prev(ep, el, BigInt(baseEpoch), op, ol)
      );
      if (rc < 0) {
        throw new Error(`cron_prev failed with code ${rc} for ${JSON.stringify(expr)}`);
      }
      return Number(decoder.decode(new Uint8Array(memory.buffer, outPtr, rc)));
    },
  };
}
