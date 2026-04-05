import { useCallback, useEffect, useState } from "react";
import { fetchInfrastructure, fetchStats } from "../utils/api";

/**
 * Custom hook that manages the infrastructure dataset and loading state.
 *
 * On mount, it loads the full dataset and spatial statistics from the API.
 * Provides a `reload` function to refresh data after filter changes.
 */
export function useInfrastructure(assetTypeFilter) {
  const [data, setData] = useState(null);
  const [stats, setStats] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [featureCollection, statsData] = await Promise.all([
        fetchInfrastructure(assetTypeFilter),
        fetchStats(),
      ]);
      setData(featureCollection);
      setStats(statsData);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }, [assetTypeFilter]);

  useEffect(() => {
    load();
  }, [load]);

  return { data, stats, loading, error, reload: load };
}
