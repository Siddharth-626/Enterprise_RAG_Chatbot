"use client";

import { useMutation, useQueryClient } from "@tanstack/react-query";

import { uploadDocuments } from "@/lib/api";
import { documentsQueryKey } from "@/lib/hooks/use-documents";
import type { MetadataTags } from "@/types/api";

interface UploadDocumentsInput {
  files: File[];
  metadata: MetadataTags;
}

export function useUploadDocumentsMutation() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: ({ files, metadata }: UploadDocumentsInput) =>
      uploadDocuments(files, metadata),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: documentsQueryKey });
    },
  });
}
