import { keepPreviousData, useQuery } from "@tanstack/react-query";

import { api, type DateRange } from "../services/api";

export function useOverview(range: DateRange) {
  return useQuery({
    queryKey: ["metrics", "overview", range.start ?? null, range.end ?? null],
    queryFn: () => api.overview(range),
    placeholderData: keepPreviousData,
  });
}

export function useEvidence(metric: string | null, range: DateRange) {
  return useQuery({
    queryKey: ["metrics", "evidence", metric, range.start ?? null, range.end ?? null],
    queryFn: () => api.evidence(metric as string, range),
    enabled: metric !== null,
  });
}
