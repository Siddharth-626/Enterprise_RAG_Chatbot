"use client";

import { FileUp, Trash2 } from "lucide-react";
import { useCallback } from "react";
import { useDropzone } from "react-dropzone";

import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { cn } from "@/lib/utils";

interface UploadDropzoneProps {
  files: File[];
  onFilesChange: (files: File[]) => void;
}

function buildFileIdentity(file: File): string {
  return `${file.name}-${file.size}-${file.lastModified}`;
}

export function UploadDropzone({ files, onFilesChange }: UploadDropzoneProps) {
  const onDrop = useCallback(
    (acceptedFiles: File[]) => {
      const merged = [...files, ...acceptedFiles];
      const uniqueMap = new Map<string, File>();

      merged.forEach((file) => {
        uniqueMap.set(buildFileIdentity(file), file);
      });

      onFilesChange(Array.from(uniqueMap.values()));
    },
    [files, onFilesChange],
  );

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    multiple: true,
  });

  const removeFile = (target: File) => {
    onFilesChange(files.filter((file) => buildFileIdentity(file) !== buildFileIdentity(target)));
  };

  return (
    <div className="space-y-3">
      <Card
        {...getRootProps()}
        className={cn(
          "cursor-pointer border-dashed border-border/80 transition-all",
          isDragActive ? "border-primary bg-primary/5" : "hover:border-primary/50",
        )}
      >
        <CardContent className="flex flex-col items-center justify-center gap-3 p-8 text-center">
          <input {...getInputProps()} />
          <div className="flex h-12 w-12 items-center justify-center rounded-2xl bg-primary/10 text-primary">
            <FileUp className="h-6 w-6" />
          </div>
          <div>
            <p className="font-medium text-slate-900">
              {isDragActive
                ? "Drop your files to upload"
                : "Drag and drop files here, or click to browse"}
            </p>
            <p className="mt-1 text-sm text-muted-foreground">
              Supports PDF, DOCX, TXT, and Markdown files.
            </p>
          </div>
        </CardContent>
      </Card>

      {files.length > 0 ? (
        <ul className="space-y-2">
          {files.map((file) => (
            <li
              key={buildFileIdentity(file)}
              className="flex items-center justify-between rounded-xl border border-border/70 bg-background/90 px-3 py-2"
            >
              <div>
                <p className="text-sm font-medium text-slate-900">{file.name}</p>
                <p className="text-xs text-muted-foreground">
                  {(file.size / 1024 / 1024).toFixed(2)} MB
                </p>
              </div>
              <Button
                type="button"
                variant="ghost"
                size="icon"
                onClick={() => removeFile(file)}
                aria-label={`Remove ${file.name}`}
              >
                <Trash2 className="h-4 w-4" />
              </Button>
            </li>
          ))}
        </ul>
      ) : null}
    </div>
  );
}
