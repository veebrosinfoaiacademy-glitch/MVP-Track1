export type Company = {
  id: number;
  name: string;
  industry?: string | null;
  country?: string | null;
  description?: string | null;
  created_at: string;
};

export type Deal = {
  id: number;
  name: string;
  acquirer: Company;
  target: Company;
  deal_value?: string | null;
  currency: string;
  announcement_date?: string | null;
  completion_date?: string | null;
  deal_type?: string | null;
  status: string;
  description?: string | null;
  created_at: string;
};

export type DealListResponse = {
  items: Deal[];
  total: number;
};

export type DealMetrics = {
  total_deals: number;
  active_deals: number;
  completed_deals: number;
  total_deal_value: string;
};
