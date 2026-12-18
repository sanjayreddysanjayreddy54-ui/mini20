import { useState, useEffect, useCallback } from "react";
import apiClient from "./api";

export function useHealthCheck() {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  const checkHealth = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const response = await apiClient.get("/api/v1/health");
      setData(response.data);
    } catch (err) {
      setError(err?.message || "Failed to reach backend server");
      setData(null);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    checkHealth();
  }, [checkHealth]);

  return { data, loading, error, refetch: checkHealth };
}
