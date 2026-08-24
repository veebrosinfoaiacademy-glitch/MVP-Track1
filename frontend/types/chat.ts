export type ChatSource = {
  document_id: number;
  filename: string;
  chunk_index: number;
  excerpt: string;
};

export type ChatResponse = {
  deal_id: number;
  question: string;
  answer: string;
  sources: ChatSource[];
};

export type AiStatus = {
  provider: string;
  ollama: string;
  llm_model: string;
  embedding_model: string;
  vector_store: string;
};
