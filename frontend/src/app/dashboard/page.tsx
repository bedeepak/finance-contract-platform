'use client';
import { useState, useCallback } from 'react';
import { useRouter } from 'next/navigation';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { useDropzone } from 'react-dropzone';
import toast from 'react-hot-toast';
import { contractsApi, analysisApi } from '@/lib/api';
import { Contract } from '@/types';
import { Sidebar } from '@/components/layout/Sidebar';
import {
  Upload, FileText, Zap, Trash2, ChevronRight,
  Clock, CheckCircle, AlertCircle, Loader2, BarChart3,
} from 'lucide-react';
import { formatDistanceToNow } from 'date-fns';

const STATUS_CONFIG = {
  uploaded: { icon: Clock, color: 'text-slate-400', bg: 'bg-slate-800', label: 'Uploaded' },
  processing: { icon: Loader2, color: 'text-brand-400', bg: 'bg-brand-900/30', label: 'Processing', spin: true },
  analyzed: { icon: CheckCircle, color: 'text-emerald-400', bg: 'bg-emerald-900/30', label: 'Analyzed' },
  reviewed: { icon: CheckCircle, color: 'text-emerald-400', bg: 'bg-emerald-900/30', label: 'Reviewed' },
  failed: { icon: AlertCircle, color: 'text-red-400', bg: 'bg-red-900/30', label: 'Failed' },
};

export default function DashboardPage() {
  const router = useRouter();
  const qc = useQueryClient();
  const [analyzing, setAnalyzing] = useState<number | null>(null);

  const { data: contracts = [], isLoading } = useQuery({
    queryKey: ['contracts'],
    queryFn: () => contractsApi.list().then((r) => r.data as Contract[]),
  });

  const uploadMutation = useMutation({
    mutationFn: (file: File) => contractsApi.upload(file),
    onSuccess: () => {
      toast.success('Contract uploaded!');
      qc.invalidateQueries({ queryKey: ['contracts'] });
    },
    onError: (err: any) => toast.error(err.response?.data?.detail || 'Upload failed.'),
  });

  const deleteMutation = useMutation({
    mutationFn: (id: number) => contractsApi.delete(id),
    onSuccess: () => {
      toast.success('Contract deleted.');
      qc.invalidateQueries({ queryKey: ['contracts'] });
    },
  });

  const onDrop = useCallback(
    (acceptedFiles: File[]) => {
      if (acceptedFiles[0]) uploadMutation.mutate(acceptedFiles[0]);
    },
    [uploadMutation]
  );

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    accept: { 'application/pdf': ['.pdf'], 'application/vnd.openxmlformats-officedocument.wordprocessingml.document': ['.docx'] },
    maxFiles: 1,
    multiple: false,
  });

  const handleAnalyze = async (contract: Contract) => {
    setAnalyzing(contract.id);
    try {
      await analysisApi.run(contract.id, true);
      toast.success('Analysis complete!');
      qc.invalidateQueries({ queryKey: ['contracts'] });
      router.push(`/clauses?contract=${contract.id}`);
    } catch (err: any) {
      toast.error(err.response?.data?.detail || 'Analysis failed.');
    } finally {
      setAnalyzing(null);
    }
  };

  const stats = {
    total: contracts.length,
    analyzed: contracts.filter((c) => ['analyzed', 'reviewed'].includes(c.status)).length,
    processing: contracts.filter((c) => c.status === 'processing').length,
  };

  return (
    <div className="flex min-h-screen">
      <Sidebar />
      <main className="flex-1 ml-64 p-8">
        {/* Header */}
        <div className="mb-8">
          <h1 className="page-header">Dashboard</h1>
          <p className="page-subtitle">Upload and analyze your contracts</p>
        </div>

        {/* Stats */}
        <div className="grid grid-cols-3 gap-4 mb-8">
          {[
            { label: 'Total Contracts', value: stats.total, icon: FileText, color: 'text-brand-400' },
            { label: 'Analyzed', value: stats.analyzed, icon: CheckCircle, color: 'text-emerald-400' },
            { label: 'Processing', value: stats.processing, icon: Loader2, color: 'text-amber-400' },
          ].map(({ label, value, icon: Icon, color }) => (
            <div key={label} className="card flex items-center gap-4">
              <div className="w-10 h-10 rounded-xl bg-surface flex items-center justify-center">
                <Icon className={`w-5 h-5 ${color}`} />
              </div>
              <div>
                <p className="text-2xl font-bold text-slate-100">{value}</p>
                <p className="text-sm text-slate-500">{label}</p>
              </div>
            </div>
          ))}
        </div>

        {/* Upload */}
        <div className="card mb-8">
          <h2 className="text-lg font-semibold text-slate-100 mb-4 flex items-center gap-2">
            <Upload className="w-5 h-5 text-brand-400" />
            Upload Contract
          </h2>
          <div
            {...getRootProps()}
            className={`border-2 border-dashed rounded-xl p-10 text-center cursor-pointer transition-all ${
              isDragActive
                ? 'border-brand-400 bg-brand-500/5'
                : 'border-surface-border hover:border-brand-500/50 hover:bg-surface/50'
            }`}
          >
            <input {...getInputProps()} />
            {uploadMutation.isPending ? (
              <div className="flex flex-col items-center gap-3">
                <Loader2 className="w-8 h-8 text-brand-400 animate-spin" />
                <p className="text-slate-400">Uploading and extracting text…</p>
              </div>
            ) : (
              <div className="flex flex-col items-center gap-3">
                <div className="w-14 h-14 rounded-2xl bg-brand-500/10 border border-brand-500/20 flex items-center justify-center">
                  <Upload className="w-7 h-7 text-brand-400" />
                </div>
                <div>
                  <p className="text-slate-200 font-medium">
                    {isDragActive ? 'Drop to upload' : 'Drag & drop or click to upload'}
                  </p>
                  <p className="text-slate-500 text-sm mt-1">PDF or DOCX, up to 20MB</p>
                </div>
              </div>
            )}
          </div>
        </div>

        {/* Contracts list */}
        <div className="card">
          <h2 className="text-lg font-semibold text-slate-100 mb-4 flex items-center gap-2">
            <BarChart3 className="w-5 h-5 text-brand-400" />
            Your Contracts
          </h2>

          {isLoading ? (
            <div className="flex items-center justify-center py-12">
              <Loader2 className="w-6 h-6 animate-spin text-brand-400" />
            </div>
          ) : contracts.length === 0 ? (
            <div className="text-center py-12 text-slate-500">
              <FileText className="w-10 h-10 mx-auto mb-3 opacity-30" />
              <p>No contracts uploaded yet.</p>
            </div>
          ) : (
            <div className="divide-y divide-surface-border">
              {contracts.map((contract) => {
                const cfg = STATUS_CONFIG[contract.status] || STATUS_CONFIG.uploaded;
                const Icon = cfg.icon;
                const isAnalyzing = analyzing === contract.id;

                return (
                  <div key={contract.id} className="py-4 flex items-center gap-4">
                    {/* File icon */}
                    <div className="w-10 h-10 rounded-xl bg-surface flex items-center justify-center flex-shrink-0">
                      <FileText className="w-5 h-5 text-slate-400" />
                    </div>

                    {/* Info */}
                    <div className="flex-1 min-w-0">
                      <p className="text-slate-100 font-medium truncate">{contract.original_filename}</p>
                      <div className="flex items-center gap-3 mt-1">
                        <span className={`flex items-center gap-1 text-xs ${cfg.color}`}>
                          <Icon className={`w-3 h-3 ${('spin' in cfg && cfg.spin) || isAnalyzing ? 'animate-spin' : ''}`} />
                          {cfg.label}
                        </span>
                        <span className="text-slate-600 text-xs">
                          {formatDistanceToNow(new Date(contract.created_at), { addSuffix: true })}
                        </span>
                        {contract.clause_count !== undefined && (
                          <span className="text-slate-500 text-xs">{contract.clause_count} clauses</span>
                        )}
                      </div>
                    </div>

                    {/* Actions */}
                    <div className="flex items-center gap-2">
                      {contract.status === 'uploaded' && (
                        <button
                          onClick={() => handleAnalyze(contract)}
                          disabled={isAnalyzing}
                          className="btn-primary text-xs py-1.5 flex items-center gap-1"
                        >
                          {isAnalyzing ? (
                            <Loader2 className="w-3 h-3 animate-spin" />
                          ) : (
                            <Zap className="w-3 h-3" />
                          )}
                          Analyze
                        </button>
                      )}
                      {['analyzed', 'reviewed'].includes(contract.status) && (
                        <button
                          onClick={() => router.push(`/clauses?contract=${contract.id}`)}
                          className="btn-secondary text-xs py-1.5 flex items-center gap-1"
                        >
                          View <ChevronRight className="w-3 h-3" />
                        </button>
                      )}
                      <button
                        onClick={() => deleteMutation.mutate(contract.id)}
                        className="p-1.5 text-slate-600 hover:text-red-400 transition-colors"
                      >
                        <Trash2 className="w-4 h-4" />
                      </button>
                    </div>
                  </div>
                );
              })}
            </div>
          )}
        </div>
      </main>
    </div>
  );
}
