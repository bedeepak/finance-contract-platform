'use client';
import { Suspense, useState } from 'react';
import { useSearchParams } from 'next/navigation';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { reviewApi, clausesApi } from '@/lib/api';
import { Clause, CLAUSE_TYPE_LABELS, RISK_BADGE, RiskLevel, ClauseType } from '@/types';
import { Sidebar } from '@/components/layout/Sidebar';
import {
  CheckCircle, Flag, MessageSquare, Loader2, Shield,
  ClipboardList, ChevronRight, Clock,
} from 'lucide-react';
import { clsx } from 'clsx';
import toast from 'react-hot-toast';

function ReviewCard({ clause, onUpdate }: { clause: Clause; onUpdate: () => void }) {
  const qc = useQueryClient();
  const [comment, setComment] = useState(clause.reviewer_comment || '');
  const [submitting, setSubmitting] = useState<string | null>(null);

  const handleAction = async (status: string) => {
    setSubmitting(status);
    try {
      await reviewApi.update(clause.id, {
        review_status: status,
        reviewer_comment: comment || undefined,
      });
      toast.success(`Clause ${status}.`);
      qc.invalidateQueries({ queryKey: ['review-queue'] });
      qc.invalidateQueries({ queryKey: ['clauses'] });
      onUpdate();
    } catch {
      toast.error('Failed to update review.');
    } finally {
      setSubmitting(null);
    }
  };

  const riskBadge = RISK_BADGE[clause.risk_level as RiskLevel];

  return (
    <div className="card animate-slide-up">
      {/* Header */}
      <div className="flex items-start justify-between mb-4">
        <div>
          <div className="flex items-center gap-2 flex-wrap">
            <h3 className="font-semibold text-slate-100">
              {CLAUSE_TYPE_LABELS[clause.clause_type as ClauseType] || clause.clause_type}
            </h3>
            <span className={clsx('text-xs px-2 py-0.5 rounded-full font-semibold', riskBadge)}>
              {clause.risk_level.toUpperCase()} RISK
            </span>
            <span className="text-xs text-slate-500">
              Confidence: {Math.round(clause.confidence_score * 100)}%
            </span>
          </div>
          <p className="text-xs text-slate-500 mt-1 flex items-center gap-1">
            <Clock className="w-3 h-3" /> Pending review
          </p>
        </div>
        <div className="flex items-center gap-2">
          <button
            onClick={() => handleAction('accepted')}
            disabled={!!submitting}
            className={clsx(
              'flex items-center gap-1.5 text-xs px-3 py-2 rounded-lg border font-medium transition-all',
              'bg-emerald-900/30 text-emerald-300 border-emerald-700 hover:bg-emerald-900/60',
              'disabled:opacity-50'
            )}
          >
            {submitting === 'accepted' ? (
              <Loader2 className="w-3.5 h-3.5 animate-spin" />
            ) : (
              <CheckCircle className="w-3.5 h-3.5" />
            )}
            Accept
          </button>
          <button
            onClick={() => handleAction('flagged')}
            disabled={!!submitting}
            className={clsx(
              'flex items-center gap-1.5 text-xs px-3 py-2 rounded-lg border font-medium transition-all',
              'bg-red-900/30 text-red-300 border-red-700 hover:bg-red-900/60',
              'disabled:opacity-50'
            )}
          >
            {submitting === 'flagged' ? (
              <Loader2 className="w-3.5 h-3.5 animate-spin" />
            ) : (
              <Flag className="w-3.5 h-3.5" />
            )}
            Flag
          </button>
        </div>
      </div>

      {/* Clause text */}
      <div className="bg-surface rounded-lg p-3 text-sm text-slate-300 font-mono leading-relaxed border border-surface-border mb-4 max-h-32 overflow-y-auto">
        {clause.original_text}
      </div>

      {/* Risk factors */}
      {clause.risk_factors && clause.risk_factors.length > 0 && (
        <div className="mb-4">
          {clause.risk_factors.map((f, i) => (
            <p key={i} className={clsx('text-xs mb-1', {
              'text-red-400': clause.risk_level === 'high',
              'text-amber-400': clause.risk_level === 'medium',
              'text-emerald-400': clause.risk_level === 'low',
            })}>
              ⚑ {f}
            </p>
          ))}
        </div>
      )}

      {/* AI explanation */}
      {clause.ai_explanation && (
        <div className="bg-blue-950/20 border border-blue-800/20 rounded-lg p-3 mb-4">
          <p className="text-xs text-blue-400 font-semibold mb-1">AI Analysis</p>
          <p className="text-xs text-slate-400 leading-relaxed">{clause.ai_explanation}</p>
        </div>
      )}

      {/* AI suggestion */}
      {clause.ai_suggestion && (
        <div className="bg-emerald-950/20 border border-emerald-800/20 rounded-lg p-3 mb-4">
          <p className="text-xs text-emerald-400 font-semibold mb-1">💡 Suggested Improvement</p>
          <p className="text-xs text-slate-400 leading-relaxed">{clause.ai_suggestion}</p>
        </div>
      )}

      {/* Comment */}
      <div className="flex gap-2">
        <div className="flex items-center gap-1.5 text-slate-500 flex-shrink-0">
          <MessageSquare className="w-4 h-4" />
        </div>
        <input
          type="text"
          className="input text-xs py-1.5 flex-1"
          placeholder="Add a review comment (optional)…"
          value={comment}
          onChange={(e) => setComment(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === 'Enter') handleAction(clause.review_status);
          }}
        />
        <button
          onClick={() => reviewApi.update(clause.id, { reviewer_comment: comment }).then(() => {
            toast.success('Comment saved.');
            qc.invalidateQueries({ queryKey: ['review-queue'] });
          })}
          className="btn-secondary text-xs py-1.5 px-3"
        >
          Comment
        </button>
      </div>
    </div>
  );
}

function ReviewContent() {
  const searchParams = useSearchParams();
  const contractId = searchParams.get('contract');
  const qc = useQueryClient();

  const { data: pendingClauses = [], isLoading, refetch } = useQuery({
    queryKey: ['review-queue', contractId],
    queryFn: () => {
      if (!contractId) return Promise.resolve([]);
      return reviewApi.getQueue(Number(contractId)).then((r) => r.data as Clause[]);
    },
    enabled: !!contractId,
  });

  const { data: allClauses = [] } = useQuery({
    queryKey: ['clauses-all', contractId],
    queryFn: () => {
      if (!contractId) return Promise.resolve([]);
      return clausesApi.getByContract(Number(contractId)).then((r) => r.data as Clause[]);
    },
    enabled: !!contractId,
  });

  const accepted = allClauses.filter((c) => c.review_status === 'accepted').length;
  const flagged = allClauses.filter((c) => c.review_status === 'flagged').length;
  const pending = allClauses.filter((c) => c.review_status === 'pending').length;
  const total = allClauses.length;
  const progress = total ? Math.round(((accepted + flagged) / total) * 100) : 0;

  return (
    <div className="flex min-h-screen">
      <Sidebar contractId={contractId || undefined} />
      <main className="flex-1 ml-64 p-8">
        <div className="mb-6">
          <h1 className="page-header">Human Review</h1>
          <p className="page-subtitle">Review AI-extracted clauses and add your assessment</p>
        </div>

        {!contractId ? (
          <div className="card text-center py-16">
            <Shield className="w-12 h-12 mx-auto mb-3 text-slate-600" />
            <p className="text-slate-400">No contract selected.</p>
          </div>
        ) : (
          <>
            {/* Progress */}
            <div className="card mb-6">
              <div className="flex items-center justify-between mb-3">
                <h3 className="text-sm font-semibold text-slate-300 flex items-center gap-2">
                  <ClipboardList className="w-4 h-4 text-brand-400" />
                  Review Progress
                </h3>
                <span className="text-sm text-brand-400 font-bold">{progress}%</span>
              </div>
              <div className="h-2 bg-surface rounded-full overflow-hidden mb-4">
                <div
                  className="h-full bg-brand-500 rounded-full transition-all"
                  style={{ width: `${progress}%` }}
                />
              </div>
              <div className="grid grid-cols-3 gap-4 text-center">
                {[
                  { label: 'Pending', count: pending, color: 'text-slate-400' },
                  { label: 'Accepted', count: accepted, color: 'text-emerald-400' },
                  { label: 'Flagged', count: flagged, color: 'text-red-400' },
                ].map(({ label, count, color }) => (
                  <div key={label}>
                    <p className={clsx('text-xl font-bold', color)}>{count}</p>
                    <p className="text-xs text-slate-500">{label}</p>
                  </div>
                ))}
              </div>
            </div>

            {/* Review queue */}
            <div>
              <h3 className="text-sm font-semibold text-slate-400 uppercase tracking-wide mb-4 flex items-center gap-2">
                <Clock className="w-4 h-4" />
                Pending Clauses ({pendingClauses.length})
              </h3>

              {isLoading ? (
                <div className="flex items-center justify-center py-12">
                  <Loader2 className="w-6 h-6 animate-spin text-brand-400" />
                </div>
              ) : pendingClauses.length === 0 ? (
                <div className="card text-center py-12">
                  <CheckCircle className="w-10 h-10 mx-auto mb-3 text-emerald-400" />
                  <p className="text-emerald-300 font-medium">All clauses reviewed!</p>
                  <p className="text-slate-500 text-sm mt-1">
                    {accepted} accepted · {flagged} flagged
                  </p>
                </div>
              ) : (
                <div className="space-y-4">
                  {pendingClauses.map((clause) => (
                    <ReviewCard key={clause.id} clause={clause} onUpdate={refetch} />
                  ))}
                </div>
              )}
            </div>

            {/* Reviewed clauses summary */}
            {allClauses.filter((c) => c.review_status !== 'pending').length > 0 && (
              <div className="mt-8">
                <h3 className="text-sm font-semibold text-slate-400 uppercase tracking-wide mb-4 flex items-center gap-2">
                  <CheckCircle className="w-4 h-4 text-emerald-400" />
                  Reviewed ({accepted + flagged})
                </h3>
                <div className="space-y-2">
                  {allClauses
                    .filter((c) => c.review_status !== 'pending')
                    .map((clause) => (
                      <div
                        key={clause.id}
                        className={clsx(
                          'flex items-center gap-3 px-4 py-3 rounded-lg border text-sm',
                          clause.review_status === 'accepted'
                            ? 'bg-emerald-950/20 border-emerald-800/30'
                            : 'bg-red-950/20 border-red-800/30'
                        )}
                      >
                        {clause.review_status === 'accepted' ? (
                          <CheckCircle className="w-4 h-4 text-emerald-400 flex-shrink-0" />
                        ) : (
                          <Flag className="w-4 h-4 text-red-400 flex-shrink-0" />
                        )}
                        <span className={clsx('font-medium capitalize', {
                          'text-emerald-300': clause.review_status === 'accepted',
                          'text-red-300': clause.review_status === 'flagged',
                        })}>
                          {CLAUSE_TYPE_LABELS[clause.clause_type as ClauseType]}
                        </span>
                        <span className={clsx('text-xs px-2 py-0.5 rounded-full', RISK_BADGE[clause.risk_level as RiskLevel])}>
                          {clause.risk_level}
                        </span>
                        {clause.reviewer_comment && (
                          <span className="text-slate-500 text-xs italic truncate">
                            "{clause.reviewer_comment}"
                          </span>
                        )}
                        <ChevronRight className="w-3 h-3 text-slate-600 ml-auto flex-shrink-0" />
                      </div>
                    ))}
                </div>
              </div>
            )}
          </>
        )}
      </main>
    </div>
  );
}

export default function ReviewPage() {
  return (
    <Suspense fallback={<div className="flex items-center justify-center min-h-screen"><Loader2 className="w-8 h-8 animate-spin text-brand-400" /></div>}>
      <ReviewContent />
    </Suspense>
  );
}
