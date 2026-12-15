import React, { useEffect, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { CheckCircle2, Clock, FileText, Loader2, XCircle } from 'lucide-react';
import { Layout } from '../components/Layout';
import { StatusBadge } from '../components/StatusBadge';
import { interviewService } from '../services/api';
import type { InterviewStatus } from '../types';

const STAGES = [
  { key: 'submitted', label: 'Submitted & Queued' },
  { key: 'transcribing', label: 'Audio Transcription (Faster-Whisper)' },
  { key: 'preprocessing', label: 'Transcript Cleaning & NLP' },
  { key: 'evaluating', label: 'Hybrid AI & Rule Evaluation' },
  { key: 'generating_report', label: 'Generating Report & PDF' },
  { key: 'completed', label: 'Completed' },
];

export const ProcessingStatusPage: React.FC = () => {
  const { id } = useParams<{ id: string }>();
  const [status, setStatus] = useState<InterviewStatus | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!id) return;
    let active = true;

    const poll = async () => {
      try {
        const res = await interviewService.getStatus(id);
        if (!active) return;
        setStatus(res);
        if (res.interview_status !== 'completed' && res.interview_status !== 'failed') {
          window.setTimeout(poll, 2000);
        }
      } catch {
        if (active) setError('Failed to fetch processing status.');
      }
    };

    poll();
    return () => {
      active = false;
    };
  }, [id]);

  return (
    <Layout>
      <div className="max-w-3xl mx-auto space-y-6">
        <div className="flex items-end justify-between pb-3 border-b border-zinc-200 dark:border-zinc-900">
          <div>
            <p className="font-mono text-[11px] uppercase tracking-wider text-zinc-500">Async Pipeline</p>
            <h1 className="text-2xl font-semibold tracking-tight mt-0.5">Processing Status</h1>
          </div>
          {status && <StatusBadge status={status.interview_status} />}
        </div>

        {error && (
          <div className="p-3 rounded-lg border border-red-500/30 bg-red-500/10 text-red-500 text-xs">
            {error}
          </div>
        )}

        {status && (
          <>
            <div className="p-6 rounded-xl bg-white dark:bg-[#09090b] border border-zinc-200 dark:border-zinc-900 space-y-5">
              <div className="flex items-center justify-between text-xs">
                <span className="font-mono uppercase text-zinc-500">
                  Stage: {status.stage.replace('_', ' ')}
                </span>
                <span className="font-mono font-semibold tabular-nums">{status.progress_percent}%</span>
              </div>
              <div className="w-full h-1.5 rounded-full bg-zinc-100 dark:bg-zinc-900 overflow-hidden">
                <div
                  className={`h-full transition-all ${
                    status.interview_status === 'failed' ? 'bg-red-500' : 'bg-emerald-500'
                  }`}
                  style={{ width: `${status.progress_percent}%` }}
                />
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-2.5">
                {STAGES.map((st, idx) => {
                  const currentIdx = STAGES.findIndex((s) => s.key === status.stage);
                  const done = status.interview_status === 'completed' || (currentIdx >= 0 && idx < currentIdx);
                  const activeStage = status.stage === st.key && status.interview_status !== 'completed';
                  return (
                    <div
                      key={st.key}
                      className="flex items-center gap-2.5 p-3 rounded-lg border border-zinc-200/70 dark:border-zinc-800/80 bg-zinc-50 dark:bg-[#0c0c0f] text-xs"
                    >
                      {status.interview_status === 'failed' && activeStage ? (
                        <XCircle className="w-4 h-4 text-red-500 shrink-0" />
                      ) : done ? (
                        <CheckCircle2 className="w-4 h-4 text-emerald-500 shrink-0" />
                      ) : activeStage ? (
                        <Loader2 className="w-4 h-4 text-sky-500 animate-spin shrink-0" />
                      ) : (
                        <Clock className="w-4 h-4 text-zinc-400 dark:text-zinc-600 shrink-0" />
                      )}
                      <span className={done ? 'font-medium' : 'text-zinc-500'}>{st.label}</span>
                    </div>
                  );
                })}
              </div>

              {status.report_ready && (
                <div className="pt-2">
                  <Link
                    to={`/interviews/${status.interview_id}/report`}
                    className="inline-flex items-center gap-2 px-4 py-2.5 rounded-lg bg-zinc-950 text-white dark:bg-white dark:text-black text-xs font-medium hover:opacity-90"
                  >
                    <FileText className="w-3.5 h-3.5" />
                    Open Performance Report
                  </Link>
                </div>
              )}
            </div>

            <div className="p-5 rounded-xl bg-white dark:bg-[#09090b] border border-zinc-200 dark:border-zinc-900">
              <h2 className="text-sm font-semibold mb-3">Worker Execution Log</h2>
              {status.jobs.length === 0 ? (
                <p className="text-xs text-zinc-500">No background jobs recorded yet.</p>
              ) : (
                <div className="space-y-2">
                  {status.jobs.map((job) => (
                    <div
                      key={job.id}
                      className="flex items-center justify-between p-3 rounded-lg bg-zinc-50 dark:bg-[#0c0c0f] border border-zinc-200/60 dark:border-zinc-800/70 text-xs"
                    >
                      <div>
                        <p className="font-mono font-medium">{job.job_type}</p>
                        <p className="text-[11px] font-mono text-zinc-500 mt-0.5">event:{job.event_id.slice(0, 12)}</p>
                      </div>
                      <div className="flex items-center gap-3">
                        <span className="font-mono text-[11px] text-zinc-500">retries:{job.retry_count}</span>
                        <StatusBadge status={job.status} />
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </>
        )}
      </div>
    </Layout>
  );
};
