'use client';
import { useState, Suspense } from 'react';
import { useSearchParams } from 'next/navigation';
import { useQuery } from '@tanstack/react-query';
import { clausesApi, exportApi } from '@/lib/api';
import { Clause, CLAUSE_TYPE_LABELS, RISK_BADGE, RISK_COLORS, RiskLevel, ClauseType } from '@/types';
import { Sidebar } from '@/components/layout/Sidebar';
import {
  ChevronDown, ChevronRight, AlertTriangle, CheckCircle,
  Flag, Download, Loader2, Filter, Lightbulb, Info, Shield,
} from 'lucide-react';
import { clsx } from 'clsx';
import { useMutation, useQueryClient } from '@tanstack/react-query';
import { reviewApi } from '@/lib/api';
import toast from 'react-hot-toast';

function ConfidenceBar({ score, label }: { score: number; label: string }) {
  const pct = Math.round(score * 100);
  const color = pct >= 80 ? 'bg-emerald-500' : pct >= 50 ? 'bg-amber-500' : 'bg-red-500';
  return (
    <div className="flex items-center gap-2">
      <span className="text-xs text-slate-500 w-24 flex-shrink-0">{label}</span>
      <div className="flex-1 h-1.5 bg-surface rounded-full overflow-hidden">
        <div className={`h-full rounded-full transition-all ${color}`} style={{ width: `${pct}%` }} />
      </div>
      <span className="text-xs text-slate-400 w-9 text-right">{pct}%</span>
    </div>
  );
}

function ClauseCard({ clause }: { clause: Clause }) {
  const [expanded, setExpanded] = useState(false);
  const [showSuggestion, setShowSuggestion] = useState(false);
  const [comment, setComment] = useState(clause.reviewer_comment || '');
  const qc = useQueryClient();

  const reviewMutation = useMutation({
    mutationFn: (data: { review_status?: string; reviewer_comment?: string }) =>
      reviewApi.update(clause.id, data),
    onSuccess: () => {
      toast.success('Review updated.');
      qc.invalidateQueries({ queryKey: ['clauses'] });
    },
  });

  const riskBadge = RISK_BADGE[clause.risk_level as RiskLevel];
  const riskColor = RISK_COLORS[clause.risk_level as RiskLevel];

  return (
    <div className={clsx(
      'border rounded-xl overflow-hidden transition-all',
      clause.risk_level === 'high' ? 'border-red-800/50' :
      clause.risk_level === 'medium' ? 'border-amber-800/50' :
      'border-emerald-800/30'
    )}>
      {/* Header */}
      <button
        onClick={() => setExpanded(!expanded)}
        className="w-full flex items-center gap-3 p-4 bg-surface-card hover:bg-slate-800/50 transition-colors text-left"
      >
        <div className={clsx('w-2 h-2 rounded-full flex-shrink-0', {
          'bg-red-500': clause.risk_level === 'high',
          'bg-amber-500': clause.risk_level === 'medium',
          'bg-emerald-500': clause.risk_level === 'low',
        })} />
        <div className="flex-1 min-w-0">
          <div className="flex items-center gap-2 flex-wrap">
            <span className="text-slate-100 font-medium text-sm">
              {CLAUSE_TYPE_LABELS[clause.clause_type as ClauseType] || clause.clause_type}
            </span>
            <span className={clsx('text-xs px-2 py-0.5 rounded-full font-semibold', riskBadge)}>
              {clause.risk_level.toUpperCase()} RISK
            </span>
            {clause.review_status === 'accepted' && (
              <span className="text-xs px-2 py-0.5 rounded-full bg-emerald-900/40 text-emerald-400 border border-emerald-800">
                ✓ Accepted
              </span>
            )}
            {clause.review_status === 'flagged' && (
              <span className="text-xs px-2 py-0.5 rounded-full bg-red-900/40 text-red-400 border border-red-800">
                ⚑ Flagged
              </span>
            )}
          </div>
          <p className="text-slate-500 text-xs mt-1 truncate max-w-xl">{clause.original_text.slice(0, 120)}…</p>
        </div>
        <div className="flex items-center gap-4 flex-shrink-0">
          <div className="text-right hidden sm:block">
            <p className="text-xs text-slate-500">Confidence</p>
            <p className={clsx('text-sm font-semibold', riskColor)}>
              {Math.round(clause.confidence_score * 100)}%
            </p>
          </div>
          {expanded ? (
            <ChevronDown className="w-4 h-4 text-slate-400" />
          ) : (
            <ChevronRight className="w-4 h-4 text-slate-400" />
          )}
        </div>
      </button>

      {/* Expanded */}
      {expanded && (
        <div className="px-4 pb-4 bg-surface-card/50 space-y-4 border-t border-surface-border animate-fade-in">
          {/* Scores */}
          <div className="pt-4 space-y-1.5">
            <ConfidenceBar score={clause.confidence_score} label="Confidence" />
            {clause.similarity_score !== undefined && clause.similarity_score !== null && (
              <ConfidenceBar score={clause.similarity_score} label="Std. Similarity" />
            )}
          </div>

          {/* Original text */}
          <div>
            <p className="text-xs font-semibold text-slate-500 uppercase tracking-wide mb-2">Clause Text</p>
            <div className="bg-surface rounded-lg p-3 text-sm text-slate-300 leading-relaxed border border-surface-border font-mono whitespace-pre-wrap">
              {clause.original_text}
            </div>
          </div>

          {/* Risk factors */}
          {clause.risk_factors && clause.risk_factors.length > 0 && (
            <div>
              <p className="text-xs font-semibold text-slate-500 uppercase tracking-wide mb-2">Risk Factors</p>
              <ul className="space-y-1">
                {clause.risk_factors.map((f, i) => (
                  <li key={i} className={clsx('flex items-start gap-2 text-sm', riskColor)}>
                    <AlertTriangle className="w-3.5 h-3.5 mt-0.5 flex-shrink-0" />
                    {f}
                  </li>
                ))}
              </ul>
            </div>
          )}

          {/* AI Explanation */}
          {clause.ai_explanation && (
            <div className="bg-blue-950/30 border border-blue-800/30 rounded-lg p-3">
              <p className="text-xs font-semibold text-blue-400 uppercase tracking-wide mb-1.5 flex items-center gap-1">
                <Info className="w-3.5 h-3.5" /> AI Analysis
              </p>
              <p className="text-sm text-slate-300 leading-relaxed">{clause.ai_explanation}</p>
            </div>
          )}

          {/* AI Suggestion toggle */}
          {clause.ai_suggestion && (
            <div>
              <button
                onClick={() => setShowSuggestion(!showSuggestion)}
                className="flex items-center gap-2 text-xs text-emerald-400 hover:text-emerald-300 font-medium"
              >
                <Lightbulb className="w-3.5 h-3.5" />
                {showSuggestion ? 'Hide' : 'Show'} Improvement Suggestion
              </button>
              {showSuggestion && (
                <div className="mt-2 bg-emerald-950/30 border border-emerald-800/30 rounded-lg p-3 animate-fade-in">
                  <p className="text-sm text-slate-300 leading-relaxed">{clause.ai_suggestion}</p>
                </div>
              )}
            </div>
          )}

          {/* Review actions */}
          <div className="pt-2 border-t border-surface-border">
            <p className="text-xs font-semibold text-slate-500 uppercase tracking-wide mb-2">Human Review</p>
            <div className="flex items-center gap-2 mb-3">
              <button
                onClick={() => reviewMutation.mutate({ review_status: 'accepted' })}
                className={clsx(
                  'flex items-center gap-1.5 text-xs px-3 py-1.5 rounded-lg border transition-all',
                  clause.review_status === 'accepted'
                    ? 'bg-emerald-900/50 text-emerald-300 border-emerald-700'
                    : 'text-slate-400 border-surface-border hover:border-emerald-700 hover:text-emerald-400'
                )}
              >
                <CheckCircle className="w-3.5 h-3.5" /> Accept
              </button>
              <button
                onClick={() => reviewMutation.mutate({ review_status: 'flagged' })}
                className={clsx(
                  'flex items-center gap-1.5 text-xs px-3 py-1.5 rounded-lg border transition-all',
                  clause.review_status === 'flagged'
                    ? 'bg-red-900/50 text-red-300 border-red-700'
                    : 'text-slate-400 border-surface-border hover:border-red-700 hover:text-red-400'
                )}
              >
                <Flag className="w-3.5 h-3.5" /> Flag
              </button>
            </div>
            <div className="flex gap-2">
              <input
                type="text"
                className="input text-xs py-1.5 flex-1"
                placeholder="Add reviewer comment…"
                value={comment}
                onChange={(e) => setComment(e.target.value)}
              />
              <button
                onClick={() => reviewMutation.mutate({ reviewer_comment: comment })}
                className="btn-secondary text-xs py-1.5 px-3"
              >
                Save
              </button>
            </div>
            {clause.reviewer_comment && (
              <p className="text-xs text-slate-500 mt-1.5 italic">"{clause.reviewer_comment}"</p>
            )}
          </div>
        </div>
      )}
    </div>
  );
}

function ClausesContent() {
  const searchParams = useSearchParams();
  const contractId = searchParams.get('contract');
  const [riskFilter, setRiskFilter] = useState<string>('all');
  const [typeFilter, setTypeFilter] = useState<string>('all');
  const [exporting, setExporting] = useState(false);

  const { data: clauses = [], isLoading } = useQuery({
    queryKey: ['clauses', contractId, riskFilter, typeFilter],
    queryFn: () => {
      if (!contractId) return Promise.resolve([]);
      const filters: any = {};
      if (riskFilter !== 'all') filters.risk_level = riskFilter;
      if (typeFilter !== 'all') filters.clause_type = typeFilter;
      return clausesApi.getByContract(Number(contractId), filters).then((r) => r.data as Clause[]);
    },
    enabled: !!contractId,
  });

  const handleExport = async () => {
    if (!contractId) return;
    setExporting(true);
    try {
      await exportApi.downloadReport(Number(contractId), `contract_${contractId}_report.docx`);
      toast.success('Report downloaded!');
    } catch {
      toast.error('Export failed.');
    } finally {
      setExporting(false);
    }
  };

  const riskCounts = {
    high: clauses.filter((c) => c.risk_level === 'high').length,
    medium: clauses.filter((c) => c.risk_level === 'medium').length,
    low: clauses.filter((c) => c.risk_level === 'low').length,
  };

  return (
    <div className="flex min-h-screen">
      <Sidebar contractId={contractId || undefined} />
      <main className="flex-1 ml-64 p-8">
        <div className="flex items-start justify-between mb-6">
          <div>
            <h1 className="page-header">Clause Analysis</h1>
            <p className="page-subtitle">
              {contractId ? `Contract #${contractId}` : 'Select a contract from the dashboard'}
            </p>
          </div>
          {contractId && (
            <button
              onClick={handleExport}
              disabled={exporting}
              className="btn-secondary flex items-center gap-2"
            >
              {exporting ? <Loader2 className="w-4 h-4 animate-spin" /> : <Download className="w-4 h-4" />}
              Export Report
            </button>
          )}
        </div>

        {!contractId ? (
          <div className="card text-center py-16">
            <Shield className="w-12 h-12 mx-auto mb-3 text-slate-600" />
            <p className="text-slate-400">No contract selected. Go to Dashboard to analyze a contract.</p>
          </div>
        ) : isLoading ? (
          <div className="flex items-center justify-center py-20">
            <Loader2 className="w-8 h-8 animate-spin text-brand-400" />
          </div>
        ) : (
          <>
            {/* Risk summary bars */}
            <div className="grid grid-cols-3 gap-4 mb-6">
              {[
                { level: 'high', label: 'High Risk', count: riskCounts.high, color: 'bg-red-500', textColor: 'text-red-400' },
                { level: 'medium', label: 'Medium Risk', count: riskCounts.medium, color: 'bg-amber-500', textColor: 'text-amber-400' },
                { level: 'low', label: 'Low Risk', count: riskCounts.low, color: 'bg-emerald-500', textColor: 'text-emerald-400' },
              ].map(({ level, label, count, color, textColor }) => (
                <button
                  key={level}
                  onClick={() => setRiskFilter(riskFilter === level ? 'all' : level)}
                  className={clsx(
                    'card text-left transition-all hover:border-opacity-100',
                    riskFilter === level ? 'ring-1 ring-brand-400' : ''
                  )}
                >
                  <div className="flex items-center justify-between mb-2">
                    <p className="text-xs text-slate-500">{label}</p>
                    <p className={clsx('text-2xl font-bold', textColor)}>{count}</p>
                  </div>
                  <div className="h-1.5 bg-surface rounded-full overflow-hidden">
                    <div
                      className={`h-full rounded-full ${color}`}
                      style={{ width: clauses.length ? `${(count / clauses.length) * 100}%` : '0%' }}
                    />
                  </div>
                </button>
              ))}
            </div>

            {/* Filters */}
            <div className="flex items-center gap-3 mb-4">
              <Filter className="w-4 h-4 text-slate-500" />
              <select
                className="input py-1.5 text-sm w-40"
                value={typeFilter}
                onChange={(e) => setTypeFilter(e.target.value)}
              >
                <option value="all">All Types</option>
                {Object.entries(CLAUSE_TYPE_LABELS).map(([k, v]) => (
                  <option key={k} value={k}>{v}</option>
                ))}
              </select>
              <select
                className="input py-1.5 text-sm w-40"
                value={riskFilter}
                onChange={(e) => setRiskFilter(e.target.value)}
              >
                <option value="all">All Risk Levels</option>
                <option value="high">High</option>
                <option value="medium">Medium</option>
                <option value="low">Low</option>
              </select>
              <span className="text-slate-500 text-sm ml-auto">{clauses.length} clauses</span>
            </div>

            {/* Clause cards */}
            {clauses.length === 0 ? (
              <div className="card text-center py-12">
                <p className="text-slate-500">No clauses found for selected filters.</p>
              </div>
            ) : (
              <div className="space-y-3">
                {clauses.map((clause) => (
                  <ClauseCard key={clause.id} clause={clause} />
                ))}
              </div>
            )}
          </>
        )}
      </main>
    </div>
  );
}

export default function ClausesPage() {
  return (
    <Suspense fallback={<div className="flex items-center justify-center min-h-screen"><Loader2 className="w-8 h-8 animate-spin text-brand-400" /></div>}>
      <ClausesContent />
    </Suspense>
  );
}
