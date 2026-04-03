"use client";

import { Activity, CalendarClock, Files } from "lucide-react";
import { useMemo } from "react";

import { DashboardStatCard } from "@/components/dashboard/dashboard-stat-card";
import { Badge } from "@/components/ui/badge";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { Spinner } from "@/components/ui/spinner";
import { useDocumentsQuery } from "@/lib/hooks/use-documents";
import { useSearchUsage } from "@/lib/hooks/use-search-usage";
import { formatTimestamp } from "@/lib/utils";

export function DashboardPage() {
  const { data, isLoading, isError, error } = useDocumentsQuery();
  const searchUsage = useSearchUsage();

  const recentDocuments = useMemo(() => {
    if (!data?.documents) {
      return [];
    }

    return [...data.documents]
      .sort(
        (a, b) =>
          new Date(b.upload_timestamp).getTime() -
          new Date(a.upload_timestamp).getTime(),
      )
      .slice(0, 6);
  }, [data?.documents]);

  const lastUploaded = recentDocuments[0];

  return (
    <div className="space-y-6">
      <section className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
        <DashboardStatCard
          label="Total Documents"
          value={String(data?.total ?? 0)}
          icon={Files}
          accentClassName="bg-blue-500/10 text-blue-700"
        />
        <DashboardStatCard
          label="Last Uploaded"
          value={lastUploaded ? formatTimestamp(lastUploaded.upload_timestamp) : "No uploads yet"}
          icon={CalendarClock}
          accentClassName="bg-emerald-500/10 text-emerald-700"
        />
        <DashboardStatCard
          label="Search Usage"
          value={`${searchUsage} queries`}
          icon={Activity}
          accentClassName="bg-amber-500/10 text-amber-700"
        />
      </section>

      <Card>
        <CardHeader>
          <CardTitle>Recent Uploads</CardTitle>
          <CardDescription>
            Latest files indexed for retrieval and citation grounding.
          </CardDescription>
        </CardHeader>
        <CardContent>
          {isLoading ? (
            <div className="flex items-center gap-2 text-muted-foreground">
              <Spinner />
              <span>Loading documents...</span>
            </div>
          ) : null}

          {isError ? (
            <p className="text-sm text-destructive">{error.message}</p>
          ) : null}

          {!isLoading && !isError && recentDocuments.length === 0 ? (
            <p className="text-sm text-muted-foreground">
              No documents uploaded yet. Go to Upload to add your knowledge base.
            </p>
          ) : null}

          {!isLoading && !isError && recentDocuments.length > 0 ? (
            <ul className="space-y-2">
              {recentDocuments.map((doc) => {
                const project = doc.metadata.custom_tags?.project;

                return (
                  <li
                    key={doc.document_id}
                    className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-border/70 bg-muted/40 px-3 py-2.5"
                  >
                    <div>
                      <p className="font-medium text-slate-800">{doc.filename}</p>
                      <p className="text-xs text-muted-foreground">
                        {formatTimestamp(doc.upload_timestamp)}
                      </p>
                    </div>
                    <div className="flex flex-wrap items-center gap-2">
                      {doc.metadata.department ? <Badge>{doc.metadata.department}</Badge> : null}
                      {doc.metadata.year ? <Badge variant="secondary">{doc.metadata.year}</Badge> : null}
                      {project ? <Badge variant="outline">{project}</Badge> : null}
                    </div>
                  </li>
                );
              })}
            </ul>
          ) : null}
        </CardContent>
      </Card>
    </div>
  );
}
