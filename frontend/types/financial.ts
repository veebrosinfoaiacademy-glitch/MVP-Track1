export type CanonicalFinancialField =
  | "period"
  | "company"
  | "revenue"
  | "gross_profit"
  | "operating_income"
  | "net_income"
  | "assets"
  | "liabilities"
  | "cash"
  | "debt";

export type FinancialDataset = {
  id: number;
  deal_id: number;
  document_id?: number | null;
  filename: string;
  original_filename: string;
  file_type: string;
  processing_status: string;
  error_message?: string | null;
  row_count: number;
  sheet_count: number;
  column_metadata?: { columns?: Array<{ name: string; dtype: string }>; sheets?: Array<{ sheet_name: string; row_count: number; columns: Array<{ name: string; dtype: string }> }> } | null;
  column_mapping?: Partial<Record<CanonicalFinancialField, string>> | null;
  uploaded_at: string;
  processed_at?: string | null;
  created_at: string;
  updated_at: string;
};

export type FinancialDatasetListResponse = {
  items: FinancialDataset[];
  total: number;
};

export type FinancialPreview = {
  dataset_id: number;
  columns: string[];
  rows: Array<Record<string, unknown>>;
  total_rows: number;
  limit: number;
  offset: number;
  sheet_name?: string | null;
};

export type FinancialSummary = {
  dataset_id: number;
  metrics: Record<string, { latest?: number | null; total?: number | null; average?: number | null; minimum?: number | null; maximum?: number | null } | null>;
  ratios: Record<string, number | null>;
};

export type FinancialTrend = {
  dataset_id: number;
  metric: string;
  data: Array<{ period: string; value: number }>;
};

export type FinancialComparison = {
  dataset_id: number;
  companies: Array<Record<string, string | number | null>>;
};

export type FinancialInsights = {
  dataset_id: number;
  insights: string[];
};
