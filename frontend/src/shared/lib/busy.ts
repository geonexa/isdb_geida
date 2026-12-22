import { useCallback, useRef, useState } from "react";

/**
 * One request at a time: `begin()` returns false while one is running. The ref blocks clicks that arrive
 * before React has drawn the disabled button; `busy` is for drawing it.
 */
export function useBusy() {
  const running = useRef(false);
  const [busy, setBusy] = useState(false);
  const begin = useCallback(() => {
    if (running.current) return false;
    running.current = true;
    setBusy(true);
    return true;
  }, []);
  const end = useCallback(() => { running.current = false; setBusy(false); }, []);
  return { busy, begin, end };
}
