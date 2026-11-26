import { useEffect, useState } from "react";

export type RequestState<T> =
  | { status: "idle" }
  | { status: "loading" }
  | { status: "error"; message: string }
  | { status: "success"; data: T };

type Settled<T> = { key: string } & (
  | { ok: true; data: T }
  | { ok: false; message: string }
);

/**
 * Run `fetcher` whenever `key` changes (null = nothing to fetch).
 * Responses for an outdated key are ignored, so the UI never shows stale results.
 */
export function useKeyedRequest<T>(
  key: string | null,
  fetcher: (signal: AbortSignal) => Promise<T>,
): RequestState<T> {
  const [settled, setSettled] = useState<Settled<T> | null>(null);

  useEffect(() => {
    if (key === null) return;
    const controller = new AbortController();
    fetcher(controller.signal).then(
      (data) => setSettled({ key, ok: true, data }),
      (err: unknown) => {
        if (controller.signal.aborted) return;
        const message = err instanceof Error ? err.message : "Something went wrong.";
        setSettled({ key, ok: false, message });
      },
    );
    return () => controller.abort();
    // fetcher is intentionally keyed by `key` only.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [key]);

  if (key === null) return { status: "idle" };
  if (settled?.key !== key) return { status: "loading" };
  return settled.ok
    ? { status: "success", data: settled.data }
    : { status: "error", message: settled.message };
}
