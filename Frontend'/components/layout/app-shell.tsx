"use client";

import { Bot, Files, LayoutDashboard, MessageSquareText, Upload } from "lucide-react";
import Link from "next/link";
import { usePathname } from "next/navigation";

import { cn } from "@/lib/utils";

interface AppShellProps {
  children: React.ReactNode;
}

const navigation = [
  {
    href: "/dashboard",
    label: "Dashboard",
    icon: LayoutDashboard,
  },
  {
    href: "/upload",
    label: "Upload",
    icon: Upload,
  },
  {
    href: "/chat",
    label: "Knowledge Chat",
    icon: MessageSquareText,
  },
  {
    href: "/documents",
    label: "Documents",
    icon: Files,
  },
];

export function AppShell({ children }: AppShellProps) {
  const pathname = usePathname();

  return (
    <div className="min-h-screen bg-gradient-to-br from-[#f4f7fb] via-[#eef4fb] to-[#f3f8f6] text-foreground">
      <div className="mx-auto flex w-full max-w-7xl gap-5 p-4 sm:p-6">
        <aside className="sticky top-6 hidden h-[calc(100vh-3rem)] w-72 shrink-0 overflow-hidden rounded-3xl border border-border/70 bg-card/95 p-5 shadow-[0_28px_60px_-45px_rgba(15,23,42,0.55)] backdrop-blur md:flex md:flex-col">
          <div className="flex items-center gap-3 rounded-2xl bg-slate-900 px-4 py-3 text-white">
            <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-white/15">
              <Bot className="h-5 w-5" />
            </div>
            <div>
              <p className="text-sm font-medium text-white/80">Enterprise AI</p>
              <h1 className="font-semibold tracking-tight">Knowledge Assistant</h1>
            </div>
          </div>

          <nav className="mt-6 space-y-1">
            {navigation.map((item) => {
              const Icon = item.icon;
              const isActive = pathname.startsWith(item.href);

              return (
                <Link
                  key={item.href}
                  href={item.href}
                  className={cn(
                    "flex items-center gap-3 rounded-xl px-3 py-2.5 text-sm font-medium transition-all",
                    isActive
                      ? "bg-primary text-primary-foreground shadow-sm"
                      : "text-slate-700 hover:bg-accent hover:text-accent-foreground",
                  )}
                >
                  <Icon className="h-4 w-4" />
                  <span>{item.label}</span>
                </Link>
              );
            })}
          </nav>

          <div className="mt-auto rounded-2xl border border-border/70 bg-background/90 p-4">
            <p className="text-xs uppercase tracking-[0.16em] text-muted-foreground">
              Connected API
            </p>
            <p className="mt-2 text-sm font-medium text-slate-800">
              {process.env.NEXT_PUBLIC_API_BASE_URL || "http://localhost:8000"}
            </p>
          </div>
        </aside>

        <div className="flex min-w-0 flex-1 flex-col gap-4">
          <header className="rounded-3xl border border-border/70 bg-card/95 px-4 py-4 shadow-[0_16px_44px_-40px_rgba(15,23,42,0.55)] sm:px-6">
            <div className="flex items-center justify-between gap-3">
              <div>
                <p className="text-xs font-semibold uppercase tracking-[0.16em] text-muted-foreground">
                  Enterprise Knowledge Assistant
                </p>
                <h2 className="mt-1 text-xl font-semibold tracking-tight text-slate-900 sm:text-2xl">
                  Retrieval-Augmented Workspace
                </h2>
              </div>
            </div>

            <nav className="mt-4 flex gap-2 overflow-x-auto pb-1 md:hidden">
              {navigation.map((item) => {
                const Icon = item.icon;
                const isActive = pathname.startsWith(item.href);

                return (
                  <Link
                    key={item.href}
                    href={item.href}
                    className={cn(
                      "inline-flex items-center gap-2 rounded-xl border px-3 py-2 text-sm font-medium transition-colors",
                      isActive
                        ? "border-primary bg-primary text-primary-foreground"
                        : "border-border bg-background text-slate-700",
                    )}
                  >
                    <Icon className="h-4 w-4" />
                    {item.label}
                  </Link>
                );
              })}
            </nav>
          </header>

          <main className="animate-fade-up">{children}</main>
        </div>
      </div>
    </div>
  );
}
