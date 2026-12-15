import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Play } from 'lucide-react';
import { Layout } from '../components/Layout';
import { interviewService } from '../services/api';

const INTERVIEW_TYPES = [
  { value: 'technical', label: 'Technical', desc: 'System depth & coding concepts' },
  { value: 'hr', label: 'HR', desc: 'Motivation, prioritization & fit' },
  { value: 'behavioral', label: 'Behavioral', desc: 'STAR scenarios & ownership' },
  { value: 'mixed', label: 'Mixed', desc: 'Technical + behavioral blend' },
];

const DIFFICULTIES = [
  { value: 'beginner', label: 'Beginner', desc: 'Foundational concepts' },
  { value: 'intermediate', label: 'Intermediate', desc: 'Production trade-offs' },
  { value: 'advanced', label: 'Advanced', desc: 'Architecture & internals' },
];

const DOMAINS = [
  'Java',
  'Python',
  'SQL',
  'Data Structures and Algorithms',
  'Machine Learning',
  'Backend Development',
  'Computer Science Fundamentals',
];

export const InterviewSetupPage: React.FC = () => {
  const navigate = useNavigate();
  const [interviewType, setInterviewType] = useState('technical');
  const [difficulty, setDifficulty] = useState('intermediate');
  const [domain, setDomain] = useState('Backend Development');
  const [numQuestions, setNumQuestions] = useState(5);
  const [creating, setCreating] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleStart = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setCreating(true);
    try {
      const created = await interviewService.create({
        interview_type: interviewType,
        difficulty,
        domain,
        num_questions: numQuestions,
      });
      await interviewService.start(created.id);
      navigate(`/interviews/${created.id}/live`);
    } catch (err: any) {
      setError(err?.response?.data?.detail || 'Could not create interview.');
    } finally {
      setCreating(false);
    }
  };

  return (
    <Layout>
      <div className="max-w-3xl mx-auto space-y-6">
        <div className="pb-2 border-b border-zinc-200 dark:border-zinc-900">
          <p className="font-mono text-[11px] uppercase tracking-wider text-zinc-500">Session Builder</p>
          <h1 className="text-2xl font-semibold tracking-tight mt-0.5">Configure Mock Interview</h1>
        </div>

        <form
          onSubmit={handleStart}
          className="p-6 rounded-xl bg-white dark:bg-[#09090b] border border-zinc-200 dark:border-zinc-900 space-y-6"
        >
          {error && (
            <div className="p-3 rounded-lg border border-red-500/30 bg-red-500/10 text-red-500 text-xs">
              {error}
            </div>
          )}

          <div>
            <label className="block text-xs font-mono uppercase tracking-wider text-zinc-500 mb-2.5">
              1. Interview Format
            </label>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-2.5">
              {INTERVIEW_TYPES.map((t) => {
                const selected = interviewType === t.value;
                return (
                  <button
                    type="button"
                    key={t.value}
                    onClick={() => setInterviewType(t.value)}
                    className={`text-left p-3.5 rounded-lg border transition-colors ${
                      selected
                        ? 'border-zinc-950 bg-zinc-950 text-white dark:border-white dark:bg-white dark:text-black'
                        : 'border-zinc-200 dark:border-zinc-800 hover:bg-zinc-50 dark:hover:bg-[#111114]'
                    }`}
                  >
                    <p className="text-sm font-medium">{t.label}</p>
                    <p className={`text-xs mt-0.5 ${selected ? 'opacity-75' : 'text-zinc-500'}`}>{t.desc}</p>
                  </button>
                );
              })}
            </div>
          </div>

          <div>
            <label className="block text-xs font-mono uppercase tracking-wider text-zinc-500 mb-2.5">
              2. Difficulty Tier
            </label>
            <div className="grid grid-cols-3 gap-2.5">
              {DIFFICULTIES.map((d) => {
                const selected = difficulty === d.value;
                return (
                  <button
                    type="button"
                    key={d.value}
                    onClick={() => setDifficulty(d.value)}
                    className={`text-left p-3 rounded-lg border transition-colors ${
                      selected
                        ? 'border-zinc-950 bg-zinc-950 text-white dark:border-white dark:bg-white dark:text-black'
                        : 'border-zinc-200 dark:border-zinc-800 hover:bg-zinc-50 dark:hover:bg-[#111114]'
                    }`}
                  >
                    <p className="text-xs font-semibold">{d.label}</p>
                    <p className={`text-[11px] mt-0.5 ${selected ? 'opacity-75' : 'text-zinc-500'}`}>{d.desc}</p>
                  </button>
                );
              })}
            </div>
          </div>

          <div>
            <label className="block text-xs font-mono uppercase tracking-wider text-zinc-500 mb-2.5">
              3. Technology / Domain
            </label>
            <select
              aria-label="Technology or Domain"
              value={domain}
              onChange={(e) => setDomain(e.target.value)}
              className="w-full px-3.5 py-2.5 rounded-lg border border-zinc-300 dark:border-zinc-800 bg-white dark:bg-[#0c0c0f] text-sm outline-none"
            >
              {DOMAINS.map((dom) => (
                <option key={dom} value={dom}>
                  {dom}
                </option>
              ))}
            </select>
          </div>

          <div>
            <div className="flex items-center justify-between mb-2">
              <label className="text-xs font-mono uppercase tracking-wider text-zinc-500">
                4. Question Count
              </label>
              <span className="font-mono text-sm font-semibold tabular-nums">{numQuestions} questions</span>
            </div>
            <input
              type="range"
              min={1}
              max={10}
              value={numQuestions}
              onChange={(e) => setNumQuestions(Number(e.target.value))}
              className="w-full accent-zinc-950 dark:accent-white"
            />
          </div>

          <div className="pt-2 border-t border-zinc-200 dark:border-zinc-900 flex items-center justify-between gap-4">
            <p className="text-xs text-zinc-500">
              Supports voice recording, text answers, and adaptive follow-ups.
            </p>
            <button
              type="submit"
              disabled={creating}
              className="px-5 py-2.5 rounded-lg bg-zinc-950 text-white dark:bg-white dark:text-black font-medium text-xs flex items-center gap-2 hover:opacity-90 disabled:opacity-50 shrink-0"
            >
              <Play className="w-3.5 h-3.5" />
              {creating ? 'Preparing...' : 'Launch Interview Session'}
            </button>
          </div>
        </form>
      </div>
    </Layout>
  );
};
