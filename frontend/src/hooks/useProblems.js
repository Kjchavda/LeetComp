import { useState, useEffect } from "react";
import { fetchProblems } from "../api";

const cache = new Map();

export function useProblems(company) {
  const [data, setData]       = useState(cache.get(company) ?? null);
  const [loading, setLoading] = useState(!cache.has(company));
  const [error, setError]     = useState(null);

  useEffect(() => {
    if (!company || cache.has(company)) return;
    setLoading(true);
    setError(null);
    fetchProblems(company)
      .then((d) => { cache.set(company, d); setData(d); })
      .catch(setError)
      .finally(() => setLoading(false));
  }, [company]);

  return { data, loading, error };
}
