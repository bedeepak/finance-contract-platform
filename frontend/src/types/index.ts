export type RiskLevel = 'low' | 'medium' | 'high';
export type ReviewStatus = 'pending' | 'accepted' | 'flagged';
export type ContractStatus = 'uploaded' | 'processing' | 'analyzed' | 'reviewed' | 'failed';
export type ClauseType =
  | 'indemnity'
  | 'sla'
  | 'termination'
  | 'liability'
  | 'confidentiality'
  | 'renewal'
  | 'payment_terms'
  | 'other';

export interface User {
  id: number;
  email: string;
  full_name?: string;
  is_active: boolean;
  is_verified: boolean;
  created_at: string;
}

export interface Contract {
  id: number;
  filename: string;
  original_filename: string;
  file_type: string;
  status: ContractStatus;
  created_at: string;
  updated_at?: string;
  extracted_text?: string;
  clause_count?: number;
}

export interface Clause {
  id: number;
  contract_id: number;
  clause_type: ClauseType;
  original_text: string;
  normalized_text?: string;
  risk_level: RiskLevel;
  confidence_score: number;
  similarity_score?: number;
  risk_factors?: string[];
  ai_explanation?: string;
  ai_suggestion?: string;
  review_status: ReviewStatus;
  reviewer_comment?: string;
  detection_method: string;
  created_at: string;
}

export interface GapAnalysis {
  id: number;
  contract_id: number;
  missing_clauses?: string[];
  non_standard_clauses?: Array<{
    clause_id: number;
    clause_type: string;
    similarity_score?: number;
    risk_level: string;
    issue: string;
  }>;
  risk_summary?: { high: number; medium: number; low: number };
  overall_risk_score?: number;
  recommendations?: string[];
  created_at: string;
}

export const CLAUSE_TYPE_LABELS: Record<ClauseType, string> = {
  indemnity: 'Indemnity',
  sla: 'SLA',
  termination: 'Termination',
  liability: 'Liability',
  confidentiality: 'Confidentiality',
  renewal: 'Renewal',
  payment_terms: 'Payment Terms',
  other: 'Other',
};

export const RISK_COLORS: Record<RiskLevel, string> = {
  high: 'text-red-400',
  medium: 'text-amber-400',
  low: 'text-emerald-400',
};

export const RISK_BG: Record<RiskLevel, string> = {
  high: 'bg-red-950 border-red-800',
  medium: 'bg-amber-950 border-amber-800',
  low: 'bg-emerald-950 border-emerald-800',
};

export const RISK_BADGE: Record<RiskLevel, string> = {
  high: 'bg-red-900/60 text-red-300 border border-red-700',
  medium: 'bg-amber-900/60 text-amber-300 border border-amber-700',
  low: 'bg-emerald-900/60 text-emerald-300 border border-emerald-700',
};
