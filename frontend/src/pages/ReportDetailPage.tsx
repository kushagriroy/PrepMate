import React, { useEffect, useState } from 'react';
import { useParams } from 'react-router-dom';
import { AlertTriangle, CheckCircle2, Download } from 'lucide-react';
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { Layout } from '../components/Layout';
import { interviewService } from '../services/api';
import type { InterviewReport } from '../types';

export const ReportDetailPage: React.FC = () => {
  const { id } = useParams<{ id: string }>();
  const [report, setReport] = useState<InterviewReport | null>(null);
  const [downloading, setDownloading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!id) return;
    interviewService
      .getReport(id)
      .then(setReport)
      .catch(() => setError('Report is not available yet.'));
  }, [id]);

  const handleDownloadPdf = async () => {
    if (!id) return;
    setDownloading(true);
    try {
      const blob = await interviewService.downloadPdf(id);
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `interview-report-${id.slice(0, 8)}.pdf`;
      a.click();
      URL.revokeObjectURL(url);
    } finally {
      setDownloading(false);
    }
  };

  if (error || !report) {
    return (
      <Layout>
        <div className="py-24 text-center text-xs font-mono text-zinc-500">{error || 'Loading report...'}</div>
      </Layout>
    );
  }

  const rd = report.report_data;
  const chartData = [
    { name: 'Technical', score: rd.scores.technical },
    { name: 'Communication', score: rd.scores.communication },
    { name: 'Relevance', score: rd.scores.relevance },
    { name: 'Structure', score: rd.scores.structure },
    { name: 'Behavioral', score: rd.scores.behavioral },
  ];

  return (
    <Layout>
      <div className="space-y-6">
        <div className="flex flex-col sm:flex-row sm:items-end sm:justify-between gap-4 pb-3 border-b border-zinc-200 dark:border-zinc-900">
          <div>
            <p className="font-mono text-[11px] uppercase tracking-wider text-zinc-500">
              {rd.domain} · {rd.interview_category} · {rd.difficulty}
            </p>
            <h1 className="text-2xl font-semibold tracking-tight mt-0.5">Performance Scorecard</h1>
            <p className="text-xs text-zinc-500 mt-0.5">
              Candidate: {rd.candidate?.name} · Duration: {rd.duration_minutes} min
            </p>
          </div>
          <button
            onClick={handleDownloadPdf}
            disabled={downloading}
            className="inline-flex items-center gap-2 px-4 py-2 rounded-lg bg-zinc-950 text-white dark:bg-white dark:text-black text-xs font-medium hover:opacity-90 disabled:opacity-50"
          >
            <Download className="w-3.5 h-3.5" />
            {downloading ? 'Rendering PDF...' : 'Export PDF'}
          </button>
        </div>

        {/* Summary Strip */}
        <div className="grid grid-cols-2 sm:grid-cols-6 gap-3">
          <div className="col-span-2 sm:col-span-1 p-4 rounded-xl bg-zinc-950 text-white dark:bg-white dark:text-black">
            <p className="text-[11px] font-mono uppercase opacity-70">Overall</p>
            <p className="text-3xl font-semibold tabular-nums mt-1">{report.overall_score}</p>
          </div>
          {chartData.map((item) => (
            <div
              key={item.name}
              className="p-4 rounded-xl bg-white dark:bg-[#09090b] border border-zinc-200 dark:border-zinc-900"
            >
              <p className="text-[11px] font-mono uppercase text-zinc-500">{item.name}</p>
              <p className="text-2xl font-semibold tabular-nums mt-1">{item.score}</p>
            </div>
          ))}
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-12 gap-4">
          <div className="lg:col-span-7 p-5 rounded-xl bg-white dark:bg-[#09090b] border border-zinc-200 dark:border-zinc-900">
            <h2 className="text-sm font-semibold mb-4">Dimension Breakdown</h2>
            <div className="h-60">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={chartData}>
                  <CartesianGrid strokeDasharray="3 3" stroke="rgba(161,161,170,0.12)" vertical={false} />
                  <XAxis dataKey="name" fontSize={11} stroke="#71717a" tickLine={false} axisLine={false} />
                  <YAxis domain={[0, 100]} fontSize={11} stroke="#71717a" tickLine={false} axisLine={false} />
                  <Tooltip
                    contentStyle={{
                      backgroundColor: '#09090b',
                      border: '1px solid #27272a',
                      borderRadius: '8px',
                      fontSize: '12px',
                      color: '#f4f4f5',
                    }}
                  />
                  <Bar dataKey="score" fill="#10b981" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>

          <div className="lg:col-span-5 space-y-4">
            <div className="p-5 rounded-xl bg-white dark:bg-[#09090b] border border-zinc-200 dark:border-zinc-900">
              <h2 className="text-sm font-semibold mb-2">Observable Speech Metrics</h2>
              <p className="text-xs font-mono text-zinc-500">
                Words: <b className="text-zinc-900 dark:text-zinc-100">{rd.filler_word_stats.total_words}</b> · Fillers:{' '}
                <b className="text-zinc-900 dark:text-zinc-100">{rd.filler_word_stats.total_fillers}</b> (
                {rd.filler_word_stats.filler_rate_percent}%)
              </p>
            </div>

            <div className="p-5 rounded-xl bg-white dark:bg-[#09090b] border border-zinc-200 dark:border-zinc-900 space-y-3">
              <h2 className="text-sm font-semibold">Study Roadmap</h2>
              <div className="flex flex-wrap gap-1.5">
                {rd.recommended_topics.map((t) => (
                  <span
                    key={t}
                    className="px-2 py-0.5 rounded border border-zinc-200 dark:border-zinc-800 bg-zinc-50 dark:bg-zinc-900 text-[11px] font-mono"
                  >
                    {t}
                  </span>
                ))}
              </div>
              <ul className="space-y-1.5 text-xs text-zinc-600 dark:text-zinc-400">
                {rd.improvement_plan.map((step, i) => (
                  <li key={i}>
                    <span className="font-mono text-zinc-400 mr-1.5">0{i + 1}.</span>
                    {step}
                  </li>
                ))}
              </ul>
            </div>
          </div>
        </div>

        {/* Question Evaluations */}
        <div className="space-y-3">
          <h2 className="text-sm font-semibold">Question-by-Question Breakdown</h2>
          {rd.question_evaluations.map((qe) => (
            <div
              key={qe.sequence_number}
              className="p-5 rounded-xl bg-white dark:bg-[#09090b] border border-zinc-200 dark:border-zinc-900 space-y-3"
            >
              <div className="flex flex-wrap items-center justify-between gap-2">
                <h3 className="text-sm font-semibold">
                  <span className="font-mono text-zinc-500 mr-2">Q{qe.sequence_number}</span>
                  {qe.question_text}
                </h3>
                <span className="font-mono text-xs font-semibold px-2.5 py-1 rounded-md bg-zinc-100 dark:bg-zinc-900 border border-zinc-200 dark:border-zinc-800 tabular-nums">
                  {qe.overall_score} / 100
                </span>
              </div>
              <p className="text-xs text-zinc-600 dark:text-zinc-400 leading-relaxed">
                <b className="text-zinc-900 dark:text-zinc-200">Answer:</b> {qe.answer_text || 'No answer submitted.'}
              </p>
              <p className="text-xs text-zinc-700 dark:text-zinc-300 leading-relaxed">
                <b className="text-zinc-900 dark:text-zinc-200">Evaluator Note:</b> {qe.feedback}
              </p>
              <div className="grid grid-cols-1 md:grid-cols-2 gap-3 pt-1">
                <div className="p-3 rounded-lg border border-emerald-500/20 bg-emerald-500/5 text-xs space-y-1">
                  <p className="font-semibold text-emerald-600 dark:text-emerald-400 flex items-center gap-1.5">
                    <CheckCircle2 className="w-3.5 h-3.5" /> Strengths
                  </p>
                  {qe.strengths.map((s, idx) => (
                    <p key={idx} className="text-zinc-600 dark:text-zinc-300">• {s}</p>
                  ))}
                </div>
                <div className="p-3 rounded-lg border border-amber-500/20 bg-amber-500/5 text-xs space-y-1">
                  <p className="font-semibold text-amber-600 dark:text-amber-400 flex items-center gap-1.5">
                    <AlertTriangle className="w-3.5 h-3.5" /> Gaps to Address
                  </p>
                  {qe.weaknesses.map((w, idx) => (
                    <p key={idx} className="text-zinc-600 dark:text-zinc-300">• {w}</p>
                  ))}
                </div>
              </div>
              {qe.suggested_answer && (
                <div className="p-3 rounded-lg bg-zinc-50 dark:bg-[#0e0e11] border border-zinc-200/70 dark:border-zinc-800/80 text-xs text-zinc-600 dark:text-zinc-300">
                  <b className="text-zinc-900 dark:text-zinc-100">Suggested Benchmark Answer:</b> {qe.suggested_answer}
                </div>
              )}
            </div>
          ))}
        </div>
      </div>
    </Layout>
  );
};
