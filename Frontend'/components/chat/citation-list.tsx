"use client";

import { ChevronDown, ChevronUp, FileText } from "lucide-react";
import { useState } from "react";

import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import type { Citation } from "@/types/api";

interface CitationListProps {
  citations: Citation[];
}

export function CitationList({ citations }: CitationListProps) {
  const [activeIndex, setActiveIndex] = useState<number | null>(null);

  if (citations.length === 0) {
    return null;
  }

  return (
    <div className="space-y-2">
      <p className="text-xs font-semibold uppercase tracking-[0.12em] text-muted-foreground">
        Citations
      </p>

      {citations.map((citation, index) => {
        const isActive = activeIndex === index;

        return (
          <Card key={`${citation.document}-${citation.page}-${index}`} className="p-2">
            <Button
              type="button"
              variant="ghost"
              className="h-auto w-full justify-between px-2 py-1.5"
              onClick={() => setActiveIndex(isActive ? null : index)}
            >
              <span className="flex items-center gap-2 text-left text-xs font-medium text-slate-800">
                <FileText className="h-3.5 w-3.5 text-primary" />
                {citation.document} - Page {citation.page ?? "N/A"}
              </span>
              {isActive ? <ChevronUp className="h-4 w-4" /> : <ChevronDown className="h-4 w-4" />}
            </Button>

            {isActive ? (
              <div className="rounded-lg bg-muted/60 px-2 py-1.5 text-xs text-muted-foreground">
                {citation.chunk_text}
              </div>
            ) : null}
          </Card>
        );
      })}
    </div>
  );
}
