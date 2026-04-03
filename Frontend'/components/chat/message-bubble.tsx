"use client";

import { ThumbsDown, ThumbsUp } from "lucide-react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";

import { CitationList } from "@/components/chat/citation-list";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { cn } from "@/lib/utils";
import type { ChatMessage } from "@/types/chat";

interface MessageBubbleProps {
  message: ChatMessage;
  onFeedback?: (message: ChatMessage, rating: number) => void;
  isFeedbackSubmitting?: boolean;
}

export function MessageBubble({
  message,
  onFeedback,
  isFeedbackSubmitting,
}: MessageBubbleProps) {
  const isAssistant = message.role === "assistant";

  return (
    <div
      className={cn(
        "flex w-full",
        isAssistant ? "justify-start" : "justify-end",
      )}
    >
      <div
        className={cn(
          "max-w-[90%] space-y-3 rounded-2xl border px-4 py-3 text-sm shadow-sm md:max-w-[80%]",
          isAssistant
            ? "border-border/80 bg-card text-slate-900"
            : "border-primary/20 bg-primary text-primary-foreground",
        )}
      >
        <ReactMarkdown
          remarkPlugins={[remarkGfm]}
          components={{
            p: ({ children }) => <p className="mb-2 last:mb-0 leading-relaxed">{children}</p>,
            ul: ({ children }) => <ul className="mb-2 list-disc space-y-1 pl-4">{children}</ul>,
            ol: ({ children }) => <ol className="mb-2 list-decimal space-y-1 pl-4">{children}</ol>,
            a: ({ children, href }) => (
              <a
                href={href}
                target="_blank"
                rel="noreferrer"
                className="font-medium underline underline-offset-4"
              >
                {children}
              </a>
            ),
            code: ({ children }) => (
              <code className="rounded bg-muted px-1 py-0.5 font-mono text-xs">
                {children}
              </code>
            ),
          }}
        >
          {message.content || "..."}
        </ReactMarkdown>

        {isAssistant && message.cached ? (
          <Badge variant="secondary" className="w-fit">
            Served from cache
          </Badge>
        ) : null}

        {isAssistant && message.citations?.length ? (
          <CitationList citations={message.citations} />
        ) : null}

        {isAssistant && message.content.trim() ? (
          <div className="flex flex-wrap items-center gap-2 border-t border-border/70 pt-2">
            <span className="text-xs text-muted-foreground">Was this answer helpful?</span>
            <Button
              type="button"
              size="sm"
              variant={message.feedbackRating === 5 ? "default" : "outline"}
              disabled={isFeedbackSubmitting}
              onClick={() => onFeedback?.(message, 5)}
            >
              <ThumbsUp className="mr-2 h-3.5 w-3.5" />
              Helpful
            </Button>
            <Button
              type="button"
              size="sm"
              variant={message.feedbackRating === 1 ? "default" : "outline"}
              disabled={isFeedbackSubmitting}
              onClick={() => onFeedback?.(message, 1)}
            >
              <ThumbsDown className="mr-2 h-3.5 w-3.5" />
              Not Helpful
            </Button>
          </div>
        ) : null}
      </div>
    </div>
  );
}
