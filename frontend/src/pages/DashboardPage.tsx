import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { ArrowUpRight, Plus } from 'lucide-react';
import {
  Area,
  AreaChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { Layout } from '../components/Layout';
import { StatusBadge } from '../components/StatusBadge';
import { analyticsService } from '../services/api';
import type { DashboardAnalytics } from '../types';

export const DashboardPage: React.FC = () => {
  const [data, setData] = useState<DashboardAnalytics | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    analyticsService
      .getDashboard()
      .then(setData)
      .catch(() => setError('Unable to load dashboard analytics.'))
      .finally(() => setLoading(false));
  }, []);

  if (loading) {
    return (
      <Layout>
        <div className="py-24 text-center text-xs font-mono text-zinc-500">Loading workspace telemetry...</div>
      </Layout>
    );
  }

  return (
    <Layout>
      <div className="space-y-6">
        {/* Header */}
        <div className="flex flex-col sm:flex-row sm:items-end sm:justify-between gap-4 pb-2 border-b border-zinc-200 dark:border-zinc-900">
          <div>
            <p className="font-mono text-[11px] uppercase tracking-wider text-zinc-500">Overview</p>
            <h1 className="text-2xl font-semibold tracking-tight mt-0.5">Interview Readiness</h1>
          </div>
          <Link
            to="/interviews/new"
            className="inline-flex items-center gap-2 px-4 py-2 rounded-lg bg-zinc-950 text-white dark:bg-white dark:text-black text-xs font-medium hover:opacity-90 transition-opacity"
          >
            <Plus className="w-3.5 h-3.5" />
            New Interview
          </Link>
        </div>

        {error && (
          <div className="p-3 rounded-lg border border-red-500/30 bg-red-500/10 text-red-500 text-xs">
            {error}
          </div>
        )}

        {data && (
          <>
            {/* Compact KPI Strip */}
            <div className="grid grid-cols-2 lg:grid-cols-5 gap-3">
              {[
                { label: 'Completed', value: String(data.total_interviews_completed), suffix: 'sessions' },
                { label: 'Average Score', value: String(data.average_score), suffix: '/ 100' },
                { label: 'Peak Score', value: String(data.highest_score), suffix: '/ 100' },
                { label: 'Technical Avg', value: String(data.technical_average), suffix: '/ 100' },
                { label: 'Communication', value: String(data.communication_average), suffix: '/ 100' },
              ].map((kpi) => (
                <div
                  key={kpi.label}
                  className="p-4 rounded-xl bg-white dark:bg-[#09090b] border border-zinc-200 dark:border-zinc-900"
                >
                  <p className="text-[11px] font-mono uppercase tracking-wider text-zinc-500">{kpi.label}</p>
                  <div className="mt-2 flex items-baseline gap-1.5">
                    <span className="text-2xl font-semibold tabular-nums tracking-tight">{kpi.value}</span>
                    <span className="text-xs text-zinc-500 font-mono">{kpi.suffix}</span>
                  </div>
                </div>
              ))}
            </div>

            {/* Bento Middle Row */}
            <div className="grid grid-cols-1 lg:grid-cols-12 gap-4">
              <div className="lg:col-span-8 p-5 rounded-xl bg-white dark:bg-[#09090b] border border-zinc-200 dark:border-zinc-900">
                <div className="flex items-center justify-between mb-4">
                  <div>
                    <h2 className="text-sm font-semibold">Score Trajectory</h2>
                    <p className="text-xs text-zinc-500">Overall vs technical performance across sessions</p>
                  </div>
                  <Link
                    to="/analytics"
                    className="inline-flex items-center gap-1 text-xs text-zinc-500 hover:text-zinc-950 dark:hover:text-white"
                  >
                    Deep dive <ArrowUpRight className="w-3.5 h-3.5" />
                  </Link>
                </div>

                {data.performance_over_time.length === 0 ? (
                  <div className="h-60 flex flex-col items-center justify-center border border-dashed border-zinc-200 dark:border-zinc-800 rounded-lg text-center px-4">
                    <p className="text-sm font-medium">No completed sessions yet</p>
                    <p className="text-xs text-zinc-500 mt-1">
                      Complete a mock interview to plot your score progression.
                    </p>
                  </div>
                ) : (
                  <div className="h-64">
                    <ResponsiveContainer width="100%" height="100%">
                      <AreaChart data={data.performance_over_time}>
                        <defs>
                          <linearGradient id="overallGrad" x1="0" y1="0" x2="0" y2="1">
                            <stop offset="5%" stopColor="#10b981" stopOpacity={0.28} />
                            <stop offset="95%" stopColor="#10b981" stopOpacity={0} />
                          </linearGradient>
                        </defs>
                        <CartesianGrid strokeDasharray="3 3" stroke="rgba(161,161,170,0.12)" vertical={false} />
                        <XAxis dataKey="date" fontSize={11} stroke="#71717a" tickLine={false} axisLine={false} />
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
                        <Area
                          type="monotone"
                          dataKey="overall_score"
                          name="Overall"
                          stroke="#10b981"
                          strokeWidth={2}
                          fill="url(#overallGrad)"
                        />
                        <Area
                          type="monotone"
                          dataKey="technical_score"
                          name="Technical"
                          stroke="#6366f1"
                          strokeWidth={1.75}
                          fill="transparent"
                        />
                      </AreaChart>
                    </ResponsiveContainer>
                  </div>
                )}
              </div>

              <div className="lg:col-span-4 space-y-4">
                <div className="p-5 rounded-xl bg-white dark:bg-[#09090b] border border-zinc-200 dark:border-zinc-900">
                  <h2 className="text-sm font-semibold mb-3">Focus Areas</h2>
                  {data.weakest_topics.length === 0 ? (
                    <p className="text-xs text-zinc-500">Topic diagnostics appear after your first evaluation.</p>
                  ) : (
                    <div className="space-y-3">
                      {data.weakest_topics.map((t) => (
                        <div key={t.topic} className="space-y-1">
                          <div className="flex items-center justify-between text-xs">
                            <span className="truncate pr-2 font-medium">{t.topic}</span>
                            <span className="font-mono tabular-nums text-zinc-500">{t.average_score}%</span>
                          </div>
                          <div className="w-full h-1.5 rounded-full bg-zinc-100 dark:bg-zinc-900 overflow-hidden">
                            <div
                              className={`h-full rounded-full ${
                                t.average_score >= 75
                                  ? 'bg-emerald-500'
                                  : t.average_score >= 55
                                  ? 'bg-amber-500'
                                  : 'bg-red-500'
                              }`}
                              style={{ width: `${Math.min(100, t.average_score)}%` }}
                            />
                          </div>
                        </div>
                      ))}
                    </div>
                  )}
                </div>

                <div className="p-5 rounded-xl bg-white dark:bg-[#09090b] border border-zinc-200 dark:border-zinc-900">
                  <h2 className="text-sm font-semibold mb-3">Speech Telemetry</h2>
                  <div className="grid grid-cols-3 gap-2">
                    <div className="p-2.5 rounded-lg bg-zinc-50 dark:bg-[#111114] border border-zinc-200/70 dark:border-zinc-800/70">
                      <p className="text-[10px] font-mono uppercase text-zinc-500">Fillers</p>
                      <p className="text-base font-semibold tabular-nums mt-0.5">
                        {data.filler_word_statistics.total_fillers}
                      </p>
                    </div>
                    <div className="p-2.5 rounded-lg bg-zinc-50 dark:bg-[#111114] border border-zinc-200/70 dark:border-zinc-800/70">
                      <p className="text-[10px] font-mono uppercase text-zinc-500">Words</p>
                      <p className="text-base font-semibold tabular-nums mt-0.5">
                        {data.filler_word_statistics.total_words}
                      </p>
                    </div>
                    <div className="p-2.5 rounded-lg bg-zinc-50 dark:bg-[#111114] border border-zinc-200/70 dark:border-zinc-800/70">
                      <p className="text-[10px] font-mono uppercase text-zinc-500">Rate</p>
                      <p className="text-base font-semibold tabular-nums mt-0.5">
                        {data.filler_word_statistics.filler_rate_percent}%
                      </p>
                    </div>
                  </div>
                </div>
              </div>
            </div>

            {/* Recent Sessions */}
            <div className="rounded-xl bg-white dark:bg-[#09090b] border border-zinc-200 dark:border-zinc-900 overflow-hidden">
              <div className="flex items-center justify-between px-5 py-4 border-b border-zinc-200 dark:border-zinc-900">
                <h2 className="text-sm font-semibold">Recent Sessions</h2>
                <Link to="/history" className="text-xs text-zinc-500 hover:text-zinc-950 dark:hover:text-white">
                  View all →
                </Link>
              </div>
              {data.recent_interviews.length === 0 ? (
                <p className="p-8 text-center text-xs text-zinc-500">
                  No interviews recorded yet. Launch a new session to begin.
                </p>
              ) : (
                <div className="overflow-x-auto">
                  <table className="w-full text-[13px] text-left">
                    <thead className="text-[11px] font-mono uppercase text-zinc-500 border-b border-zinc-200 dark:border-zinc-900 bg-zinc-50/50 dark:bg-[#060608]">
                      <tr>
                        <th className="py-2.5 px-5 font-medium">Domain</th>
                        <th className="py-2.5 px-4 font-medium">Type</th>
                        <th className="py-2.5 px-4 font-medium">Difficulty</th>
                        <th className="py-2.5 px-4 font-medium">Status</th>
                        <th className="py-2.5 px-4 font-medium">Score</th>
                        <th className="py-2.5 px-5 text-right font-medium">Action</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-zinc-100 dark:divide-zinc-900">
                      {data.recent_interviews.map((iv) => (
                        <tr key={iv.id} className="hover:bg-zinc-50 dark:hover:bg-[#0e0e11] transition-colors">
                          <td className="py-3 px-5 font-medium">
                            {iv.domain}
                            {iv.is_demo && (
                              <span className="ml-2 text-[10px] font-mono px-1.5 py-0.5 rounded border border-zinc-300 dark:border-zinc-700 text-zinc-500">
                                DEMO
                              </span>
                            )}
                          </td>
                          <td className="py-3 px-4 capitalize text-zinc-500">{iv.interview_type}</td>
                          <td className="py-3 px-4 capitalize text-zinc-500">{iv.difficulty}</td>
                          <td className="py-3 px-4">
                            <StatusBadge status={iv.status} />
                          </td>
                          <td className="py-3 px-4 font-mono tabular-nums font-medium">
                            {iv.overall_score !== null ? `${iv.overall_score}` : '—'}
                          </td>
                          <td className="py-3 px-5 text-right">
                            {iv.status === 'completed' ? (
                              <Link
                                to={`/interviews/${iv.id}/report`}
                                className="text-xs font-medium text-zinc-950 dark:text-white hover:underline"
                              >
                                Report →
                              </Link>
                            ) : iv.status === 'submitted' || iv.status === 'processing' ? (
                              <Link
                                to={`/interviews/${iv.id}/status`}
                                className="text-xs font-medium text-amber-500 hover:underline"
                              >
                                Pipeline →
                              </Link>
                            ) : (
                              <Link
                                to={`/interviews/${iv.id}/live`}
                                className="text-xs font-medium text-sky-500 hover:underline"
                              >
                                Resume →
                              </Link>
                            )}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </div>
          </>
        )}
      </div>
    </Layout>
  );
};
