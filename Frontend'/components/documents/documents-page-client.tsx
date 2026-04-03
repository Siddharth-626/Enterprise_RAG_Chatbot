"use client";

import { useMemo } from "react";

import { DocumentTable } from "@/components/documents/document-table";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { useDeleteDocumentMutation } from "@/lib/hooks/use-delete-document";
import { useDocumentsQuery } from "@/lib/hooks/use-documents";

export function DocumentsPageClient() {
  const { data, isLoading, isError, error } = useDocumentsQuery();
  const deleteMutation = useDeleteDocumentMutation();

  const sortedDocuments = useMemo(() => {
    if (!data?.documents) {
      return [];
    }

    return [...data.documents].sort(
      (a, b) =>
        new Date(b.upload_timestamp).getTime() -
        new Date(a.upload_timestamp).getTime(),
    );
  }, [data?.documents]);

  const onDelete = async (documentId: string) => {
    const confirmed = window.confirm(
      "Delete this document? Its chunks will be removed from retrieval.",
    );

    if (!confirmed) {
      return;
    }

    await deleteMutation.mutateAsync(documentId);
  };

  return (
    <Card>
      <CardHeader>
        <CardTitle>Document Management</CardTitle>
        <CardDescription>
          Review indexed files, inspect metadata tags, and remove outdated knowledge.
        </CardDescription>
      </CardHeader>
      <CardContent>
        <DocumentTable
          documents={sortedDocuments}
          isLoading={isLoading}
          isDeleting={deleteMutation.isPending}
          errorMessage={isError ? error.message : deleteMutation.error?.message}
          onDelete={onDelete}
        />
      </CardContent>
    </Card>
  );
}
