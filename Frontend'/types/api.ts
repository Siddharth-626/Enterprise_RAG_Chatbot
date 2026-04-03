export interface MetadataTags {
  department?: string;
  year?: string;
  project?: string;
}

export interface DocumentMetadata {
  department: string | null;
  year: string | null;
  custom_tags: Record<string, string>;
}

export interface DocumentUploadResponse {
  document_id: string;
  filename: string;
  num_chunks: number;
  upload_timestamp: string;
  metadata: DocumentMetadata;
}

export interface DocumentListItem {
  document_id: string;
  filename: string;
  num_chunks: number;
  upload_timestamp: string;
  metadata: DocumentMetadata;
}

export interface DocumentListResponse {
  documents: DocumentListItem[];
  total: number;
}

export interface DocumentDeleteResponse {
  document_id: string;
  deleted: boolean;
}

export interface Citation {
  document: string;
  page: number | null;
  chunk_text: string;
}

export interface AskRequest {
  question: string;
  filters?: Record<string, unknown>;
  top_k?: number;
}

export interface AskResponse {
  answer: string;
  citations: Citation[];
  cached: boolean;
}

export interface FeedbackRequest {
  question: string;
  answer: string;
  rating: number;
}

export interface FeedbackResponse {
  id: string;
  recorded_at: string;
}
