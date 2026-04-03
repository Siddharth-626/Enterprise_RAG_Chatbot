import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { ChatWindow } from "@/components/chat/chat-window";

export function ChatPageClient() {
  return (
    <Card>
      <CardHeader>
        <CardTitle>Knowledge Chat</CardTitle>
        <CardDescription>
          Ask questions across your uploaded documents and review cited evidence.
        </CardDescription>
      </CardHeader>
      <CardContent>
        <ChatWindow />
      </CardContent>
    </Card>
  );
}
