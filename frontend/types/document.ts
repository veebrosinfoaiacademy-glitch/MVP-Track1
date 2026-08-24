export type ProcessingStatus = "uploaded" | "processing" | "completed" | "failed";
export type IndexingStatus = "not_indexed" | "indexing" | "indexed" | "failed";

export type DealDocument = {
  id: number;
  deal_id: number;
  filename: string;
  original_filename: string;
  file_type: string;
  file_size: number;
  processing_status: ProcessingStatus;
  error_message?: string | null;
  indexing_status: IndexingStatus;
  indexing_error?: string | null;
  uploaded_at: string;
  processed_at?: string | null;
  indexed_at?: string | null;
  extraction_metadata?: Record<string, unknown> | null;
};

export type DocumentDetail = DealDocument & {
  extracted_text_preview?: string | null;
  preview_truncated: boolean;
};

export type DocumentListResponse = {
  items: DealDocument[];
  total: number;
};

export type DocumentUploadResponse = {
  document: DealDocument;
  message: string;
};

export type DocumentIndexResponse = {
  document_id: number;
  indexing_status: IndexingStatus;
  indexed_at?: string | null;
  indexing_error?: string | null;
  chunk_count: number;
  message: string;
};
