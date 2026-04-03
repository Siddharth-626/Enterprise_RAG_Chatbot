import { Trash2 } from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Spinner } from "@/components/ui/spinner";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { formatTimestamp } from "@/lib/utils";
import type { DocumentListItem } from "@/types/api";

interface DocumentTableProps {
  documents: DocumentListItem[];
  isLoading: boolean;
  isDeleting: boolean;
  errorMessage?: string;
  onDelete: (documentId: string) => void;
}

export function DocumentTable({
  documents,
  isLoading,
  isDeleting,
  errorMessage,
  onDelete,
}: DocumentTableProps) {
  if (isLoading) {
    return (
      <div className="flex items-center gap-2 text-muted-foreground">
        <Spinner />
        <span>Loading documents...</span>
      </div>
    );
  }

  if (errorMessage) {
    return <p className="text-sm text-destructive">{errorMessage}</p>;
  }

  if (documents.length === 0) {
    return (
      <p className="text-sm text-muted-foreground">
        No documents found. Upload your first file to start asking questions.
      </p>
    );
  }

  return (
    <Table>
      <TableHeader>
        <TableRow>
          <TableHead>Filename</TableHead>
          <TableHead>Upload Date</TableHead>
          <TableHead>Metadata</TableHead>
          <TableHead className="w-28">Actions</TableHead>
        </TableRow>
      </TableHeader>
      <TableBody>
        {documents.map((document) => {
          const project = document.metadata.custom_tags?.project;

          return (
            <TableRow key={document.document_id}>
              <TableCell>
                <div>
                  <p className="font-medium text-slate-900">{document.filename}</p>
                  <p className="text-xs text-muted-foreground">
                    {document.num_chunks} chunks
                  </p>
                </div>
              </TableCell>
              <TableCell>{formatTimestamp(document.upload_timestamp)}</TableCell>
              <TableCell>
                <div className="flex flex-wrap gap-2">
                  {document.metadata.department ? (
                    <Badge>{document.metadata.department}</Badge>
                  ) : null}
                  {document.metadata.year ? (
                    <Badge variant="secondary">{document.metadata.year}</Badge>
                  ) : null}
                  {project ? <Badge variant="outline">{project}</Badge> : null}
                </div>
              </TableCell>
              <TableCell>
                <Button
                  variant="outline"
                  size="sm"
                  disabled={isDeleting}
                  onClick={() => onDelete(document.document_id)}
                >
                  <Trash2 className="mr-2 h-4 w-4" />
                  Delete
                </Button>
              </TableCell>
            </TableRow>
          );
        })}
      </TableBody>
    </Table>
  );
}
