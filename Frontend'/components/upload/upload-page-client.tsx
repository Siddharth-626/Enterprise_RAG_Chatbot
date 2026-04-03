"use client";

import { CheckCircle2, UploadCloud } from "lucide-react";
import { useEffect, useMemo, useState } from "react";

import { MetadataForm, type MetadataFormValues } from "@/components/upload/metadata-form";
import { UploadDropzone } from "@/components/upload/upload-dropzone";
import { Button } from "@/components/ui/button";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { Spinner } from "@/components/ui/spinner";
import { useUploadDocumentsMutation } from "@/lib/hooks/use-upload-documents";
import { formatTimestamp, getErrorMessage } from "@/lib/utils";
import type { DocumentUploadResponse } from "@/types/api";

const defaultMetadata: MetadataFormValues = {
  department: "",
  year: "",
  project: "",
};

export function UploadPageClient() {
  const [files, setFiles] = useState<File[]>([]);
  const [metadata, setMetadata] = useState<MetadataFormValues>(defaultMetadata);
  const [uploaded, setUploaded] = useState<DocumentUploadResponse[]>([]);
  const [localError, setLocalError] = useState<string | null>(null);
  const [uploadElapsedSeconds, setUploadElapsedSeconds] = useState(0);

  const uploadMutation = useUploadDocumentsMutation();

  const totalSizeMb = useMemo(
    () => files.reduce((sum, file) => sum + file.size, 0) / 1024 / 1024,
    [files],
  );

  useEffect(() => {
    if (!uploadMutation.isPending) {
      setUploadElapsedSeconds(0);
      return;
    }

    const startedAt = Date.now();
    const timer = window.setInterval(() => {
      setUploadElapsedSeconds(Math.max(1, Math.floor((Date.now() - startedAt) / 1000)));
    }, 1000);

    return () => {
      window.clearInterval(timer);
    };
  }, [uploadMutation.isPending]);

  const onUpload = async () => {
    if (files.length === 0) {
      setLocalError("Please select at least one file.");
      return;
    }

    setLocalError(null);

    try {
      const result = await uploadMutation.mutateAsync({
        files,
        metadata,
      });

      setUploaded(result);
      setFiles([]);
    } catch (error) {
      setLocalError(getErrorMessage(error));
    }
  };

  return (
    <div className="grid gap-6 lg:grid-cols-[1.2fr_0.8fr]">
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <UploadCloud className="h-5 w-5 text-primary" />
            Upload Knowledge Documents
          </CardTitle>
          <CardDescription>
            Drag and drop multiple files, attach metadata tags, and index them for RAG search.
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-6">
          <UploadDropzone files={files} onFilesChange={setFiles} />
          <MetadataForm value={metadata} onChange={setMetadata} />

          <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-border/70 bg-muted/40 p-3">
            <p className="text-sm text-muted-foreground">
              {files.length} files selected ({totalSizeMb.toFixed(2)} MB total)
            </p>
            <Button onClick={onUpload} disabled={uploadMutation.isPending}>
              {uploadMutation.isPending ? (
                <>
                  <Spinner className="mr-2" />
                  Uploading
                </>
              ) : (
                "Upload Documents"
              )}
            </Button>
          </div>

          {localError ? <p className="text-sm text-destructive">{localError}</p> : null}

          {uploadMutation.isPending ? (
            <p className="text-sm text-muted-foreground">
              Upload request sent. Processing time: {uploadElapsedSeconds}s. First upload after
              backend restart can take longer while models warm up.
            </p>
          ) : null}
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle>Latest Upload Results</CardTitle>
          <CardDescription>
            Confirm chunking and indexing status after upload completes.
          </CardDescription>
        </CardHeader>
        <CardContent>
          {uploaded.length === 0 ? (
            <p className="text-sm text-muted-foreground">
              No uploads in this session yet.
            </p>
          ) : (
            <ul className="space-y-2">
              {uploaded.map((item) => (
                <li
                  key={item.document_id}
                  className="rounded-xl border border-border/70 bg-background/90 px-3 py-2"
                >
                  <div className="flex items-start justify-between gap-2">
                    <div>
                      <p className="font-medium text-slate-900">{item.filename}</p>
                      <p className="text-xs text-muted-foreground">
                        {item.num_chunks} chunks indexed
                      </p>
                    </div>
                    <CheckCircle2 className="h-4 w-4 text-emerald-600" />
                  </div>
                  <p className="mt-1 text-xs text-muted-foreground">
                    Uploaded {formatTimestamp(item.upload_timestamp)}
                  </p>
                </li>
              ))}
            </ul>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
