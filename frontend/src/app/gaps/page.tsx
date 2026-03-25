'use client';
import { Suspense } from 'react';
import { useSearchParams } from 'next/navigation';
import { useQuery } from '@tanstack/react-query';
import { analysisApi } from '@/lib/api';
import { GapAnalysis } from '@/types';
import { Sidebar } from '@/components/layout/Sidebar';
import {
  AlertTriangle, CheckCircle, XCircle, Loader2,
  TrendingUp, List, Shield, BookOpen,
} from 'lucide-react';
import { clsx } from 'clsx';

function RiskGauge({ score }: { score: number }) {
  const angle = (score / 100) * 180;
  const color = score >= 70 ? '#dc2626' : score >= 40 ? '#d97706' : '#059669';
  const label = score >= 70 ? 'HIGH RISK' : score >= 40 ? 'MODERATE RISK' : 'LOW RISK';
  const labelColor = score >= 70 ? 'text-red-400' : score >= 40 ? 'text-amber-400' : 'text-emerald-400';

  return (
    <div className="flex flex-col items-center">
      <div className="relative w-48 h-24 overflow-hidden">
        {/* Background arc */}
        <svg viewBox="0 0 200 100" className="w-full h-full">
          <path d="M 10 100 A 90 90 0 0 1 190 100" fill="none" stroke="#334155" strokeWidth="16" strokeLinecap="round" />
          {/* Green zone */}
          <path d="M 10 100 A 90 90 0 0 1 80 14" fill="none" stroke="#059669" strokeWidth="16" strokeLinecap="round" opacity="0.3" />
          {/* Amber zone */}
          <path d="M 80 14 A 90 90 0 0 1 150 14" fill="none" stroke="#d97706" strokeWidth="16" strokeLinecap="round" opacity="0.3" />
          {/* Red zone */}
          <path d="M 150 14 A 90 90 0 0 1 190 100" fill="none" stroke="#dc2626" strokeWidth="16" strokeLinecap="round" opacity="0.3" />
          {/* Needle */}
          <line
            x1="100" y1="100"
            x2={100 + 70 * Math.cos((angle - 180) * Math.PI / 180)}
            y2={100 + 70 * Math.sin((angle - 180) * Math.PI / 180)}
            stroke={color} strokeWidth="3" strokeLinecap="round"
          />
          <circle cx="100" cy="100" r="5" fill={color} />
        </svg>
      </div>
      <p className="text-3xl font-bold text-slate-100 -mt-2">{score}</p>
      <p className={clsx('text-sm font-semibold mt-1', labelColor)}>{label}</p>
      <p className="text-xs text-slate-500 mt-0.5">Overall Risk Score (0–100)</p>
    </div>
  );
}

function GapContent() {
  const searchParams = useSearchParams();
  const contractId = searchParams.get('contract');

  const { data: gap, isLoading, error } = useQuery({
    queryKey: ['gap', contractId],
    queryFn: () => analysisApi.getGap(Number(contractId)).then((r) => r.data as GapAnalysis),
    enabled: !!contractId,
    retry: false,
  });

  return (
    <div className="flex min-h-screen">
      <Sidebar contractId={contractId || undefined} />
      <main className="flex-1 ml-64 p-8">
        <div className="mb-6">
          <h1 className="page-header">Gap Analysis</h1>
          <p className="page-subtitle">Missing clauses, non-standard language, and risk summary</p>
        </div>

        {!contractId ? (
          <div className="card text-center py-16">
            <Shield className="w-12 h-12 mx-auto mb-3 text-slate-600" />
            <p className="text-slate-400">No contract selected.</p>
          </div>
        ) : isLoading ? (
          <div className="flex items-center justify-center py-20">
            <Loader2 className="w-8 h-8 animate-spin text-brand-400" />
          </div>
        ) : error || !gap ? (
          <div className="card text-center py-12">
            <XCircle className="w-10 h-10 mx-auto mb-3 text-slate-600" />
            <p className="text-slate-400">No gap analysis found. Run analysis from the Dashboard first.</p>
          </div>
        ) : (
          <div className="space-y-6">
            {/* Top row: gauge + risk breakdown */}
            <div className="grid grid-cols-2 gap-6">
              {/* Gauge */}
              <div className="card flex flex-col items-center justify-center py-6">
                <RiskGauge score={gap.overall_risk_score ?? 0} />
              </div>

              {/* Risk breakdown */}
              <div className="card">
                <h3 className="text-sm font-semibold text-slate-400 uppercase tracking-wide mb-4 flex items-center gap-2">
                  <TrendingUp className="w-4 h-4" /> Risk Breakdown
                </h3>
                <div className="space-y-4">
                  {[
                    { level: 'high', label: 'High Risk', color: 'bg-red-500', textColor: 'text-red-400' },
                    { level: 'medium', label: 'Medium Risk', color: 'bg-amber-500', textColor: 'text-amber-400' },
                    { level: 'low', label: 'Low Risk', color: 'bg-emerald-500', textColor: 'text-emerald-400' },
                  ].map(({ level, label, color, textColor }) => {
                    const count = gap.risk_summary?.[level as keyof typeof gap.risk_summary] ?? 0;
                    const total = Object.values(gap.risk_summary ?? {}).reduce((a, b) => a + b, 0);
                    const pct = total ? (count / total) * 100 : 0;
                    return (
                      <div key={level}>
                        <div className="flex justify-between mb-1">
                          <span className={clsx('text-sm font-medium', textColor)}>{label}</span>
                          <span className="text-sm text-slate-400">{count} clauses</span>
                        </div>
                        <div className="h-2 bg-surface rounded-full overflow-hidden">
                          <div className={`h-full rounded-full ${color} transition-all`} style={{ width: `${pct}%` }} />
                        </div>
                      </div>
                    );
                  })}
                </div>
              </div>
            </div>

            {/* Recommendations */}
            {gap.recommendations && gap.recommendations.length > 0 && (
              <div className="card">
                <h3 className="text-sm font-semibold text-slate-400 uppercase tracking-wide mb-4 flex items-center gap-2">
                  <BookOpen className="w-4 h-4" /> Recommendations
                </h3>
                <div className="space-y-2">
                  {gap.recommendations.map((rec, i) => {
                    const isHigh = rec.startsWith('⚠️');
                    const isMod = rec.startsWith('⚠️ MODERATE');
                    const isOk = rec.startsWith('✅');
                    return (
                      <div
                        key={i}
                        className={clsx(
                          'flex items-start gap-3 p-3 rounded-lg border text-sm',
                          isHigh && !isMod ? 'bg-red-950/40 border-red-800/40 text-red-300' :
                          isMod ? 'bg-amber-950/40 border-amber-800/40 text-amber-300' :
                          isOk ? 'bg-emerald-950/40 border-emerald-800/40 text-emerald-300' :
                          'bg-surface border-surface-border text-slate-300'
                        )}
                      >
                        {isHigh ? <AlertTriangle className="w-4 h-4 flex-shrink-0 mt-0.5" /> :
                         isOk ? <CheckCircle className="w-4 h-4 flex-shrink-0 mt-0.5" /> :
                         <List className="w-4 h-4 flex-shrink-0 mt-0.5" />}
                        {rec}
                      </div>
                    );
                  })}
                </div>
              </div>
            )}

            {/* Missing clauses */}
            {gap.missing_clauses && gap.missing_clauses.length > 0 && (
              <div className="card">
                <h3 className="text-sm font-semibold text-slate-400 uppercase tracking-wide mb-4 flex items-center gap-2">
                  <XCircle className="w-4 h-4 text-red-400" /> Missing Clauses
                </h3>
                <div className="grid grid-cols-2 gap-3">
                  {gap.missing_clauses.map((mc) => {
                    const isRecommended = mc.includes('(recommended)');
                    return (
                      <div
                        key={mc}
                        className={clsx(
                          'flex items-center gap-3 p-3 rounded-lg border text-sm',
                          isRecommended
                            ? 'bg-amber-950/20 border-amber-800/30 text-amber-300'
                            : 'bg-red-950/30 border-red-800/30 text-red-300'
                        )}
                      >
                        <XCircle className="w-4 h-4 flex-shrink-0" />
                        <div>
                          <p className="font-medium capitalize">{mc.replace('_', ' ')}</p>
                          <p className="text-xs opacity-70 mt-0.5">
                            {isRecommended ? 'Recommended' : 'Required'}
                          </p>
                        </div>
                      </div>
                    );
                  })}
                </div>
              </div>
            )}

            {/* Non-standard clauses */}
            {gap.non_standard_clauses && gap.non_standard_clauses.length > 0 && (
              <div className="card">
                <h3 className="text-sm font-semibold text-slate-400 uppercase tracking-wide mb-4 flex items-center gap-2">
                  <AlertTriangle className="w-4 h-4 text-amber-400" /> Non-Standard Clauses
                </h3>
                <div className="space-y-3">
                  {gap.non_standard_clauses.map((ns, i) => (
                    <div key={i} className="bg-amber-950/20 border border-amber-800/30 rounded-lg p-3">
                      <div className="flex items-center justify-between mb-1">
                        <p className="text-sm font-semibold text-amber-300 capitalize">
                          {ns.clause_type.replace('_', ' ')}
                        </p>
                        {ns.similarity_score !== null && ns.similarity_score !== undefined && (
                          <span className="text-xs text-slate-500">
                            Similarity: {Math.round(ns.similarity_score * 100)}%
                          </span>
                        )}
                      </div>
                      <p className="text-sm text-slate-400">{ns.issue}</p>
                    </div>
                  ))}
                </div>
              </div>
            )}

            {/* All clear */}
            {(!gap.missing_clauses || gap.missing_clauses.length === 0) &&
              (!gap.non_standard_clauses || gap.non_standard_clauses.length === 0) && (
              <div className="card text-center py-8">
                <CheckCircle className="w-10 h-10 mx-auto mb-3 text-emerald-400" />
                <p className="text-emerald-300 font-medium">No gaps detected!</p>
                <p className="text-slate-500 text-sm mt-1">All standard clause types are present and compliant.</p>
              </div>
            )}
          </div>
        )}
      </main>
    </div>
  );
}

export default function GapsPage() {
  return (
    <Suspense fallback={<div className="flex items-center justify-center min-h-screen"><Loader2 className="w-8 h-8 animate-spin text-brand-400" /></div>}>
      <GapContent />
    </Suspense>
  );
}
