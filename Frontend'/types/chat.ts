import { Citation } from "@/types/api";

export type ChatRole = "user" | "assistant";

export interface ChatMessage {
  id: string;
  role: ChatRole;
  content: string;
  citations?: Citation[];
  createdAt: string;
  cached?: boolean;
  feedbackRating?: number;
}
