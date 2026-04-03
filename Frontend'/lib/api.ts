import axios, { AxiosError } from "axios";

import type {
  AskRequest,
  AskResponse,
  Citation,
  DocumentDeleteResponse,
  DocumentListResponse,
  DocumentUploadResponse,
  FeedbackRequest,
  FeedbackResponse,
  MetadataTags,
} from "@/types/api";

const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_BASE_URL?.replace(/\/$/, "") ||
  "http://localhost:8000";

interface ApiErrorBody {
  detail?:
    | string
    | Array<{
        msg?: string;
        loc?: Array<string | number>;
      }>;
}

interface StreamAskCallbacks {
  onChunk: (chunk: string) => void;
  onCitations?: (citations: Citation[]) => void;
  onComplete?: (result: AskResponse) => void;
}

function formatApiDetail(detail: ApiErrorBody["detail"] | undefined): string | null {
  if (typeof detail === "string") {
    return detail;
  }

  if (Array.isArray(detail) && detail.length > 0) {
    const first = detail[0];
    const location = first.loc?.join(".");
    return location
      ? `${location}: ${first.msg ?? "Invalid request."}`
      : (first.msg ?? "Invalid request.");
  }

  return null;
}

export const apiClient = axios.create({
  baseURL: API_BASE_URL,
  timeout: 180_000,
  headers: {
    "Content-Type": "application/json",
  },
});

apiClient.interceptors.response.use(
  (response) => response,
  (error: AxiosError<ApiErrorBody>) => {
    const detail = error.response?.data?.detail;

    let message = "Unexpected API error. Please try again.";

    if (error.code === "ECONNABORTED") {
      message =
        "Upload is taking too long and timed out. Please try again or reduce file size.";
    } else {
      const formattedDetail = formatApiDetail(detail);
      if (formattedDetail) {
        message = formattedDetail;
      } else if (error.message) {
        message = error.message;
      }
    }

    return Promise.reject(new Error(message));
  },
);

export async function getDocuments(): Promise<DocumentListResponse> {
  const response = await apiClient.get<DocumentListResponse>("/documents");
  return response.data;
}

export async function uploadDocuments(
  files: File[],
  metadata: MetadataTags,
): Promise<DocumentUploadResponse[]> {
  const formData = new FormData();

  files.forEach((file) => {
    formData.append("files", file);
  });

  const metadataPayload: {
    department?: string;
    year?: string;
    custom_tags?: Record<string, string>;
  } = {};

  if (metadata.department?.trim()) {
    metadataPayload.department = metadata.department.trim();
  }

  if (metadata.year?.trim()) {
    metadataPayload.year = metadata.year.trim();
  }

  if (metadata.project?.trim()) {
    metadataPayload.custom_tags = {
      project: metadata.project.trim(),
    };
  }

  formData.append("metadata", JSON.stringify(metadataPayload));

  const response = await apiClient.post<DocumentUploadResponse[]>(
    "/upload-documents",
    formData,
    {
      headers: {
        "Content-Type": "multipart/form-data",
      },
    },
  );

  if (!Array.isArray(response.data)) {
    throw new Error("Upload completed but server returned an unexpected response.");
  }

  return response.data;
}

export async function deleteDocument(
  documentId: string,
): Promise<DocumentDeleteResponse> {
  const response = await apiClient.delete<DocumentDeleteResponse>(
    `/documents/${documentId}`,
  );
  return response.data;
}

export async function askQuestion(payload: AskRequest): Promise<AskResponse> {
  const response = await apiClient.post<AskResponse>("/ask", payload);
  return response.data;
}

export async function submitFeedback(
  payload: FeedbackRequest,
): Promise<FeedbackResponse> {
  const response = await apiClient.post<FeedbackResponse>("/feedback", payload);
  return response.data;
}

async function parseEventStream(
  stream: ReadableStream<Uint8Array>,
  onMessage: (data: string) => void,
): Promise<void> {
  const reader = stream.getReader();
  const decoder = new TextDecoder();
  let buffer = "";

  while (true) {
    const { done, value } = await reader.read();
    if (done) {
      break;
    }

    buffer += decoder.decode(value, { stream: true });
    const events = buffer.split("\n\n");
    buffer = events.pop() ?? "";

    for (const event of events) {
      const lines = event
        .split("\n")
        .map((line) => line.trim())
        .filter(Boolean);

      for (const line of lines) {
        if (!line.startsWith("data:")) {
          continue;
        }

        onMessage(line.slice(5).trim());
      }
    }
  }

  if (buffer.startsWith("data:")) {
    onMessage(buffer.slice(5).trim());
  }
}

export async function streamAskQuestion(
  payload: AskRequest,
  callbacks: StreamAskCallbacks,
): Promise<AskResponse> {
  const response = await fetch(`${API_BASE_URL}/ask`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify(payload),
  });

  if (!response.ok) {
    let message = "Failed to fetch answer.";

    try {
      const data = (await response.json()) as ApiErrorBody;
      const formattedDetail = formatApiDetail(data.detail);
      if (formattedDetail) {
        message = formattedDetail;
      }
    } catch {
      // Ignore JSON parsing failures and keep generic error.
    }

    throw new Error(message);
  }

  const contentType = response.headers.get("content-type") ?? "";

  if (contentType.includes("text/event-stream") && response.body) {
    let answer = "";
    let citations: Citation[] = [];
    let cached = false;

    await parseEventStream(response.body, (rawData) => {
      try {
        const event = JSON.parse(rawData) as
          | string
          | {
              token?: string;
              answer?: string;
              citations?: Citation[];
              cached?: boolean;
              type?: string;
            };

        if (typeof event === "string") {
          answer += event;
          callbacks.onChunk(event);
          return;
        }

        if (typeof event.cached === "boolean") {
          cached = event.cached;
        }

        if (Array.isArray(event.citations)) {
          citations = event.citations;
          callbacks.onCitations?.(citations);
        }

        if (typeof event.token === "string") {
          answer += event.token;
          callbacks.onChunk(event.token);
          return;
        }

        if (typeof event.answer === "string") {
          const delta = event.answer.slice(answer.length);
          answer = event.answer;
          if (delta) {
            callbacks.onChunk(delta);
          }
        }
      } catch {
        answer += rawData;
        callbacks.onChunk(rawData);
      }
    });

    const finalResult: AskResponse = {
      answer,
      citations,
      cached,
    };

    callbacks.onComplete?.(finalResult);
    return finalResult;
  }

  const result = (await response.json()) as AskResponse;
  callbacks.onChunk(result.answer);

  callbacks.onCitations?.(result.citations);
  callbacks.onComplete?.(result);
  return result;
}
