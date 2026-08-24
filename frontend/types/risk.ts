export type RiskCategory = "Legal" | "Financial" | "Regulatory" | "Operational" | "Commercial" | "Tax" | "Compliance" | "Other";
export type RiskSeverity = "High" | "Medium" | "Low";
export type RiskStatus = "Open" | "Reviewed" | "Accepted" | "Mitigated";

export type Risk = {
  id: number;
  deal_id: number;
  document_id?: number | null;
  category: RiskCategory;
  severity: RiskSeverity;
  title: string;
  description: string;
  source_text: string;
  source_reference?: string | null;
  analysis_confidence?: string | null;
  status: RiskStatus;
  created_at: string;
  updated_at: string;
  document_filename?: string | null;
};

export type RiskListResponse = {
  items: Risk[];
  total: number;
};

export type DealRiskAnalysisResponse = {
  deal_id: number;
  documents_analyzed: number;
  documents_failed: number;
  risks_created: number;
  risks_skipped: number;
  errors: string[];
};
