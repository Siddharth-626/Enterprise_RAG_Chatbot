import { LucideIcon } from "lucide-react";

import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { cn } from "@/lib/utils";

interface DashboardStatCardProps {
  label: string;
  value: string;
  icon: LucideIcon;
  accentClassName?: string;
}

export function DashboardStatCard({
  label,
  value,
  icon: Icon,
  accentClassName,
}: DashboardStatCardProps) {
  return (
    <Card className="relative overflow-hidden">
      <div
        className={cn(
          "absolute right-4 top-4 flex h-10 w-10 items-center justify-center rounded-xl bg-primary/10 text-primary",
          accentClassName,
        )}
      >
        <Icon className="h-5 w-5" />
      </div>
      <CardHeader>
        <CardTitle className="text-sm font-medium text-muted-foreground">{label}</CardTitle>
      </CardHeader>
      <CardContent>
        <p className="text-3xl font-semibold tracking-tight text-slate-900">{value}</p>
      </CardContent>
    </Card>
  );
}
