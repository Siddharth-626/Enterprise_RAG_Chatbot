"use client";

import { useMutation } from "@tanstack/react-query";

import { submitFeedback } from "@/lib/api";
import type { FeedbackRequest } from "@/types/api";

export function useFeedbackMutation() {
  return useMutation({
    mutationFn: (payload: FeedbackRequest) => submitFeedback(payload),
  });
}
