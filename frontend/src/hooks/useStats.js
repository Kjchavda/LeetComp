import { useState, useEffect, useCallback } from "react";
import { fetchStats } from "../api";

export function useStats() {
  const [data, setData]       = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError]     = useState(null);

  const refetch = useCallback(() => {
    setLoading(true);
    setError(null);
    return fetchStats()
      .then(setData)
      .catch(setError)
      .finally(() => setLoading(false));
  }, []);

  useEffect(() => {
    refetch();
  }, [refetch]);

  return { data, loading, error, refetch };
}
