import { keepPreviousData, useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { api } from "../services/api";

export function useRuns() {
  return useQuery({ queryKey: ["runs"], queryFn: api.listRuns });
}

export function useRun(id: number | null) {
  return useQuery({
    queryKey: ["runs", id],
    queryFn: () => api.getRun(id as number),
    enabled: id !== null,
  });
}

export function useRemovedRows(runId: number | null, reason: string, page: number, pageSize: number) {
  return useQuery({
    queryKey: ["runs", runId, "removed", reason, page],
    queryFn: () =>
      api.listRemoved(runId as number, {
        reason: reason || undefined,
        limit: pageSize,
        offset: page * pageSize,
      }),
    enabled: runId !== null,
    placeholderData: keepPreviousData,
  });
}

export function useUploadFile() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: api.uploadFile,
    onSettled: () => {
      void queryClient.invalidateQueries({ queryKey: ["runs"] });
      void queryClient.invalidateQueries({ queryKey: ["metrics"] });
    },
  });
}

export function useLoadDemo() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: api.loadDemo,
    onSettled: () => {
      void queryClient.invalidateQueries({ queryKey: ["runs"] });
      void queryClient.invalidateQueries({ queryKey: ["metrics"] });
    },
  });
}
