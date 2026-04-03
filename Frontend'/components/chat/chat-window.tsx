"use client";

import { ArrowUpRight, Sparkles } from "lucide-react";
import { useEffect, useMemo, useRef, useState } from "react";

import { MessageBubble } from "@/components/chat/message-bubble";
import { Button } from "@/components/ui/button";
import { Textarea } from "@/components/ui/textarea";
import { streamAskQuestion } from "@/lib/api";
import { useFeedbackMutation } from "@/lib/hooks/use-feedback";
import { incrementSearchUsage } from "@/lib/hooks/use-search-usage";
import { getErrorMessage } from "@/lib/utils";
import type { ChatMessage } from "@/types/chat";

function createMessageId(): string {
  if (typeof crypto !== "undefined" && typeof crypto.randomUUID === "function") {
    return crypto.randomUUID();
  }

  return `${Date.now()}-${Math.random().toString(36).slice(2)}`;
}

const starterMessage: ChatMessage = {
  id: "starter-message",
  role: "assistant",
  content:
    "Ask any question about your uploaded documents. I will answer using retrieved context and include citations.",
  createdAt: new Date().toISOString(),
};

export function ChatWindow() {
  const [messages, setMessages] = useState<ChatMessage[]>([starterMessage]);
  const [question, setQuestion] = useState("");
  const [isStreaming, setIsStreaming] = useState(false);
  const [errorText, setErrorText] = useState<string | null>(null);
  const [feedbackTargetId, setFeedbackTargetId] = useState<string | null>(null);

  const feedbackMutation = useFeedbackMutation();
  const historyRef = useRef<HTMLDivElement>(null);

  const sortedMessages = useMemo(
    () =>
      [...messages].sort(
        (a, b) => new Date(a.createdAt).getTime() - new Date(b.createdAt).getTime(),
      ),
    [messages],
  );

  useEffect(() => {
    const target = historyRef.current;
    if (!target) {
      return;
    }

    target.scrollTo({
      top: target.scrollHeight,
      behavior: "smooth",
    });
  }, [sortedMessages, isStreaming]);

  const onAsk = async () => {
    const trimmedQuestion = question.trim();

    if (!trimmedQuestion || isStreaming) {
      return;
    }

    const userMessage: ChatMessage = {
      id: createMessageId(),
      role: "user",
      content: trimmedQuestion,
      createdAt: new Date().toISOString(),
    };

    const assistantMessageId = createMessageId();
    const assistantMessage: ChatMessage = {
      id: assistantMessageId,
      role: "assistant",
      content: "",
      citations: [],
      createdAt: new Date().toISOString(),
    };

    setMessages((prev) => [...prev, userMessage, assistantMessage]);
    setQuestion("");
    setErrorText(null);
    setIsStreaming(true);

    try {
      await streamAskQuestion(
        {
          question: trimmedQuestion,
          top_k: 5,
          filters: {},
        },
        {
          onChunk: (chunk) => {
            setMessages((prev) =>
              prev.map((message) =>
                message.id === assistantMessageId
                  ? {
                      ...message,
                      content: `${message.content}${chunk}`,
                    }
                  : message,
              ),
            );
          },
          onCitations: (citations) => {
            setMessages((prev) =>
              prev.map((message) =>
                message.id === assistantMessageId
                  ? {
                      ...message,
                      citations,
                    }
                  : message,
              ),
            );
          },
          onComplete: (result) => {
            setMessages((prev) =>
              prev.map((message) =>
                message.id === assistantMessageId
                  ? {
                      ...message,
                      cached: result.cached,
                      citations: result.citations,
                    }
                  : message,
              ),
            );
          },
        },
      );

      incrementSearchUsage();
    } catch (error) {
      const message = getErrorMessage(error);
      setErrorText(message);
      setMessages((prev) =>
        prev.map((item) =>
          item.id === assistantMessageId
            ? {
                ...item,
                content: `I could not retrieve an answer. ${message}`,
              }
            : item,
        ),
      );
    } finally {
      setIsStreaming(false);
    }
  };

  const onFeedback = async (assistantMessage: ChatMessage, rating: number) => {
    const currentIndex = messages.findIndex((message) => message.id === assistantMessage.id);
    if (currentIndex <= 0) {
      return;
    }

    const previousQuestion = [...messages]
      .slice(0, currentIndex)
      .reverse()
      .find((message) => message.role === "user");

    if (!previousQuestion) {
      return;
    }

    try {
      setFeedbackTargetId(assistantMessage.id);
      await feedbackMutation.mutateAsync({
        question: previousQuestion.content,
        answer: assistantMessage.content,
        rating,
      });

      setMessages((prev) =>
        prev.map((message) =>
          message.id === assistantMessage.id
            ? {
                ...message,
                feedbackRating: rating,
              }
            : message,
        ),
      );
    } finally {
      setFeedbackTargetId(null);
    }
  };

  return (
    <div className="grid gap-4">
      <div
        ref={historyRef}
        className="h-[62vh] space-y-4 overflow-y-auto rounded-2xl border border-border/70 bg-background/95 p-4 shadow-inner"
      >
        {sortedMessages.map((message) => (
          <MessageBubble
            key={message.id}
            message={message}
            onFeedback={onFeedback}
            isFeedbackSubmitting={feedbackTargetId === message.id}
          />
        ))}
      </div>

      {errorText ? <p className="text-sm text-destructive">{errorText}</p> : null}

      <div className="rounded-2xl border border-border/70 bg-card p-3 shadow-sm">
        <div className="mb-2 flex items-center gap-2 text-xs font-semibold uppercase tracking-[0.12em] text-muted-foreground">
          <Sparkles className="h-3.5 w-3.5" />
          Ask with retrieval grounding
        </div>

        <Textarea
          rows={4}
          value={question}
          placeholder="Ask about policy, contracts, engineering docs, or any uploaded knowledge..."
          onChange={(event) => setQuestion(event.target.value)}
          onKeyDown={(event) => {
            if (event.key === "Enter" && !event.shiftKey) {
              event.preventDefault();
              void onAsk();
            }
          }}
        />

        <div className="mt-3 flex items-center justify-between">
          <p className="text-xs text-muted-foreground">
            Press Enter to send. Use Shift + Enter for a new line.
          </p>
          <Button onClick={onAsk} disabled={isStreaming || !question.trim()}>
            {isStreaming ? "Streaming..." : "Ask Knowledge Base"}
            <ArrowUpRight className="ml-2 h-4 w-4" />
          </Button>
        </div>
      </div>
    </div>
  );
}
