import { useCallback, useEffect, useState } from "react";

import { ApiError } from "./api";

export function useApi<T>(loader: () => Promise<T>, dependencies: unknown[] = []) {
  const [data, setData] = useState<T | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const load = useCallback(async () => {
    setLoading(true); setError(null);
    try { setData(await loader()); }
    catch (error) { setError(error instanceof Error ? error.message : "Request failed"); }
    finally { setLoading(false); }
  }, dependencies); // eslint-disable-line react-hooks/exhaustive-deps
  useEffect(() => { void load(); }, [load]);
  return { data, loading, error, reload: load, setData };
}

export function errorMessage(error: unknown) {
  return error instanceof ApiError || error instanceof Error ? error.message : "Request failed";
}

export function formObject(form: HTMLFormElement): Record<string, string> {
  return Object.fromEntries(
    [...new FormData(form).entries()].map(([key, value]) => [key, String(value)]),
  );
}
