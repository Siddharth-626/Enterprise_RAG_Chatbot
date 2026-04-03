"use client";

import { useMutation, useQueryClient } from "@tanstack/react-query";

import { deleteDocument } from "@/lib/api";
import { documentsQueryKey } from "@/lib/hooks/use-documents";

export function useDeleteDocumentMutation() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (documentId: string) => deleteDocument(documentId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: documentsQueryKey });
    },
  });
}
