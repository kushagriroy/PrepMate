import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { Calendar, Plus, Trash2 } from 'lucide-react';
import { Layout } from '../components/Layout';
import { StatusBadge } from '../components/StatusBadge';
import { interviewService } from '../services/api';
import type { InterviewListItem } from '../types';

const CATEGORIES = [
  { value: '', label: 'All' },
  { value: 'technical', label: 'Technical' },
  { value: 'hr', label: 'HR' },
  { value: 'behavioral', label: 'Behavioral' },
  { value: 'mixed', label: 'Mixed' },
];

export const InterviewHistoryPage: React.FC = () => {
  const [items, setItems] = useState<InterviewListItem[]>([]);
  const [page, setPage] = useState(1);
  const [totalPages, setTotalPages] = useState(1);
  const [totalCount, setTotalCount] = useState(0);
  const [category, setCategory] = useState('');
  const [dateFrom, setDateFrom] = useState('');
  const [selectedIds, setSelectedIds] = useState<string[]>([]);
  const [loading, setLoading] = useState(true);

  const loadHistory = async () => {
    setLoading(true);
    try {
      const res = await interviewService.list({
        page,
        page_size: 8,
        category: category || undefined,
        date_from: dateFrom ? new Date(dateFrom).toISOString() : undefined,
      });
      setItems(res.items);
      setTotalPages(res.total_pages);
      setTotalCount(res.total);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadHistory();
  }, [page, category, dateFrom]);

  const handleDelete = async (id: string) => {
    await interviewService.remove(id);
    setSelectedIds((prev) => prev.filter((x) => x !== id));
    loadHistory();
  };

  const toggleCompare = (id: string) => {
    setSelectedIds((prev) =>
      prev.includes(id) ? prev.filter((x) => x !== id) : prev.length < 3 ? [...prev, id] : prev
    );
  };

  const comparedItems = items.filter((item) => selectedIds.includes(item.id));

  return (
    <Layout>
      <div className="space-y-6">
        <div className="flex flex-col sm:flex-row sm:items-end sm:justify-between gap-4 pb-3 border-b border-zinc-200 dark:border-zinc-900">
          <div>
            <p className="font-mono text-[11px] uppercase tracking-wider text-zinc-500">Archive</p>
            <h1 className="text-2xl font-semibold tracking-tight mt-0.5">Interview History</h1>
          </div>
          <span className="font-mono text-xs text-zinc-500 tabular-nums">{totalCount} total sessions</span>
        </div>

        {/* Filter Toolbar */}
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
          <div className="inline-flex p-1 rounded-lg bg-zinc-100 dark:bg-[#09090b] border border-zinc-200 dark:border-zinc-900">
            {CATEGORIES.map((cat) => (
              <button
                key={cat.value || 'all'}
                type="button"
                onClick={() => {
                  setPage(1);
                  setCategory(cat.value);
                }}
                className={`px-3 py-1.5 rounded-md text-xs font-medium transition-colors ${
                  category === cat.value
                    ? 'bg-white text-zinc-950 shadow-sm dark:bg-zinc-800 dark:text-white'
                    : 'text-zinc-500 hover:text-zinc-900 dark:hover:text-zinc-200'
                }`}
              >
                {cat.label}
              </button>
            ))}
          </div>

          <div className="flex items-center gap-2">
            <div className="relative flex items-center">
              <Calendar className="w-3.5 h-3.5 text-zinc-500 absolute left-3 pointer-events-none" />
              <input
                type="date"
                value={dateFrom}
                onChange={(e) => {
                  setPage(1);
                  setDateFrom(e.target.value);
                }}
                className="pl-8 pr-3 py-1.5 rounded-lg border border-zinc-200 dark:border-zinc-800 bg-white dark:bg-[#09090b] text-xs font-mono outline-none"
              />
            </div>
            {dateFrom && (
              <button
                type="button"
                onClick={() => setDateFrom('')}
                className="text-xs text-zinc-500 hover:text-zinc-900 dark:hover:text-white px-2 py-1"
              >
                Reset
              </button>
            )}
          </div>
        </div>

        {comparedItems.length >= 2 && (
          <div className="p-4 rounded-xl bg-white dark:bg-[#09090b] border border-zinc-300 dark:border-zinc-800 space-y-3">
            <div className="flex items-center justify-between">
              <h2 className="text-xs font-mono uppercase tracking-wider text-zinc-500">
                Side-by-Side Comparison ({comparedItems.length})
              </h2>
              <button
                type="button"
                onClick={() => setSelectedIds([])}
                className="text-xs text-zinc-500 hover:text-zinc-900 dark:hover:text-white"
              >
                Clear selection
              </button>
            </div>
            <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
              {comparedItems.map((c) => (
                <div
                  key={c.id}
                  className="p-3.5 rounded-lg bg-zinc-50 dark:bg-[#111114] border border-zinc-200 dark:border-zinc-800"
                >
                  <p className="text-sm font-medium">{c.domain}</p>
                  <p className="text-[11px] font-mono text-zinc-500 capitalize mt-0.5">
                    {c.interview_type} · {c.difficulty}
                  </p>
                  <p className="text-xl font-semibold tabular-nums mt-2">
                    {c.overall_score !== null && c.overall_score !== undefined ? `${c.overall_score}` : 'Pending'}
                    {c.overall_score !== null && c.overall_score !== undefined && (
                      <span className="text-xs font-mono text-zinc-500 ml-1">/ 100</span>
                    )}
                  </p>
                </div>
              ))}
            </div>
          </div>
        )}

        <div className="rounded-xl bg-white dark:bg-[#09090b] border border-zinc-200 dark:border-zinc-900 overflow-hidden">
          {loading ? (
            <p className="py-16 text-center text-xs font-mono text-zinc-500">Loading sessions...</p>
          ) : items.length === 0 ? (
            <div className="py-16 px-4 text-center space-y-3">
              <p className="text-sm font-medium">No sessions found</p>
              <p className="text-xs text-zinc-500">
                Adjust your filters or start a new mock interview session.
              </p>
              <Link
                to="/interviews/new"
                className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-lg bg-zinc-950 text-white dark:bg-white dark:text-black text-xs font-medium"
              >
                <Plus className="w-3.5 h-3.5" />
                Start Mock Interview
              </Link>
            </div>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-[13px] text-left">
                <thead className="text-[11px] font-mono uppercase text-zinc-500 border-b border-zinc-200 dark:border-zinc-900 bg-zinc-50/50 dark:bg-[#050507]">
                  <tr>
                    <th className="py-2.5 px-4 font-medium">Cmp</th>
                    <th className="py-2.5 px-4 font-medium">Domain</th>
                    <th className="py-2.5 px-4 font-medium">Type</th>
                    <th className="py-2.5 px-4 font-medium">Difficulty</th>
                    <th className="py-2.5 px-4 font-medium">Date</th>
                    <th className="py-2.5 px-4 font-medium">Status</th>
                    <th className="py-2.5 px-4 font-medium">Score</th>
                    <th className="py-2.5 px-4 text-right font-medium">Actions</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-zinc-100 dark:divide-zinc-900">
                  {items.map((iv) => (
                    <tr key={iv.id} className="hover:bg-zinc-50 dark:hover:bg-[#0e0e11] transition-colors">
                      <td className="py-3 px-4">
                        <input
                          type="checkbox"
                          checked={selectedIds.includes(iv.id)}
                          onChange={() => toggleCompare(iv.id)}
                          className="accent-zinc-950 dark:accent-white"
                        />
                      </td>
                      <td className="py-3 px-4 font-medium">
                        {iv.domain}
                        {iv.is_demo && (
                          <span className="ml-2 text-[10px] font-mono px-1.5 py-0.5 rounded border border-zinc-300 dark:border-zinc-700 text-zinc-500">
                            DEMO
                          </span>
                        )}
                      </td>
                      <td className="py-3 px-4 capitalize text-zinc-500">{iv.interview_type}</td>
                      <td className="py-3 px-4 capitalize text-zinc-500">{iv.difficulty}</td>
                      <td className="py-3 px-4 font-mono text-xs text-zinc-500">
                        {new Date(iv.created_at).toLocaleDateString()}
                      </td>
                      <td className="py-3 px-4">
                        <StatusBadge status={iv.status} />
                      </td>
                      <td className="py-3 px-4 font-mono tabular-nums font-medium">
                        {iv.overall_score !== null && iv.overall_score !== undefined ? `${iv.overall_score}` : '—'}
                      </td>
                      <td className="py-3 px-4 text-right">
                        <div className="inline-flex items-center gap-3">
                          {iv.status === 'completed' ? (
                            <Link
                              to={`/interviews/${iv.id}/report`}
                              className="text-xs font-medium text-zinc-950 dark:text-white hover:underline"
                            >
                              Report →
                            </Link>
                          ) : (
                            <Link
                              to={`/interviews/${iv.id}/live`}
                              className="text-xs font-medium text-sky-500 hover:underline"
                            >
                              Resume →
                            </Link>
                          )}
                          <button
                            onClick={() => handleDelete(iv.id)}
                            title="Delete interview"
                            className="text-zinc-400 hover:text-red-500 transition-colors"
                          >
                            <Trash2 className="w-3.5 h-3.5" />
                          </button>
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}

          <div className="flex items-center justify-between px-4 py-3 border-t border-zinc-200 dark:border-zinc-900 text-xs">
            <span className="font-mono text-zinc-500">
              Page {page} / {totalPages}
            </span>
            <div className="flex gap-2">
              <button
                disabled={page <= 1}
                onClick={() => setPage((p) => p - 1)}
                className="px-3 py-1.5 rounded-md border border-zinc-200 dark:border-zinc-800 disabled:opacity-40 hover:bg-zinc-100 dark:hover:bg-zinc-900"
              >
                Prev
              </button>
              <button
                disabled={page >= totalPages}
                onClick={() => setPage((p) => p + 1)}
                className="px-3 py-1.5 rounded-md border border-zinc-200 dark:border-zinc-800 disabled:opacity-40 hover:bg-zinc-100 dark:hover:bg-zinc-900"
              >
                Next
              </button>
            </div>
          </div>
        </div>
      </div>
    </Layout>
  );
};
