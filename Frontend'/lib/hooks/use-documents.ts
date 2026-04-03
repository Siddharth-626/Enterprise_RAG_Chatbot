"use client";

import { useQuery } from "@tanstack/react-query";

import { getDocuments } from "@/lib/api";

export const documentsQueryKey = ["documents"];

export function useDocumentsQuery() {
  return useQuery({
    queryKey: documentsQueryKey,
    queryFn: getDocuments,
    staleTime: 30_000,
  });
}
