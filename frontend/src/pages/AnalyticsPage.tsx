import React, { useEffect, useState } from 'react';
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { Layout } from '../components/Layout';
import { analyticsService } from '../services/api';
import type { PerformanceAnalytics } from '../types';

export const AnalyticsPage: React.FC = () => {
  const [perf, setPerf] = useState<PerformanceAnalytics | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    analyticsService
      .getPerformance()
      .then(setPerf)
      .finally(() => setLoading(false));
  }, []);

  return (
    <Layout>
      <div className="space-y-6">
        <div className="pb-3 border-b border-zinc-200 dark:border-zinc-900">
          <p className="font-mono text-[11px] uppercase tracking-wider text-zinc-500">Telemetry</p>
          <h1 className="text-2xl font-semibold tracking-tight mt-0.5">Performance Analytics</h1>
        </div>

        {loading || !perf ? (
          <p className="py-20 text-center text-xs font-mono text-zinc-500">Loading performance metrics...</p>
        ) : (
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
            <div className="p-5 rounded-xl bg-white dark:bg-[#09090b] border border-zinc-200 dark:border-zinc-900">
              <h2 className="text-sm font-semibold mb-4">Multi-Dimension Score Trend</h2>
              <div className="h-64">
                <ResponsiveContainer width="100%" height="100%">
                  <LineChart data={perf.score_trend}>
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
                    <Legend wrapperStyle={{ fontSize: '12px' }} />
                    <Line type="monotone" dataKey="overall_score" name="Overall" stroke="#10b981" strokeWidth={2} />
                    <Line type="monotone" dataKey="technical" name="Technical" stroke="#6366f1" strokeWidth={1.75} />
                    <Line type="monotone" dataKey="relevance" name="Relevance" stroke="#f59e0b" strokeWidth={1.75} />
                  </LineChart>
                </ResponsiveContainer>
              </div>
            </div>

            <div className="p-5 rounded-xl bg-white dark:bg-[#09090b] border border-zinc-200 dark:border-zinc-900">
              <h2 className="text-sm font-semibold mb-4">Average Score by Domain</h2>
              <div className="h-64">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={perf.domain_breakdown}>
                    <CartesianGrid strokeDasharray="3 3" stroke="rgba(161,161,170,0.12)" vertical={false} />
                    <XAxis dataKey="domain" fontSize={11} stroke="#71717a" tickLine={false} axisLine={false} />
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
                    <Bar dataKey="average_score" name="Avg Score" fill="#6366f1" radius={[4, 4, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>
          </div>
        )}
      </div>
    </Layout>
  );
};
