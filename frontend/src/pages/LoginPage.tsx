import React, { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { ArrowRight, Command, Sparkles } from 'lucide-react';
import { useAuth } from '../context/AuthContext';

export const LoginPage: React.FC = () => {
  const { login } = useAuth();
  const navigate = useNavigate();
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setSubmitting(true);
    try {
      await login(email, password);
      navigate('/dashboard');
    } catch (err: any) {
      setError(err?.response?.data?.detail || 'Failed to sign in. Check your credentials.');
    } finally {
      setSubmitting(false);
    }
  };

  const fillDemoAccount = () => {
    setEmail('demo.candidate@interviewcopilot.dev');
    setPassword('DemoPass123!');
  };

  return (
    <div className="min-h-screen grid lg:grid-cols-2 bg-zinc-50 dark:bg-black text-zinc-950 dark:text-zinc-100">
      {/* Left Architectural Panel */}
      <div className="hidden lg:flex flex-col justify-between p-12 border-r border-zinc-200 dark:border-zinc-900 bg-white dark:bg-[#050506] bg-subtle-grid">
        <div className="flex items-center gap-2.5">
          <div className="w-8 h-8 rounded-lg bg-zinc-950 dark:bg-white text-white dark:text-black flex items-center justify-center">
            <Command className="w-4 h-4" />
          </div>
          <span className="font-semibold tracking-tight">PrepMate</span>
        </div>

        <div className="max-w-md space-y-5">
          <p className="font-mono text-xs uppercase tracking-widest text-zinc-500">
            Voice · Transcripts · Hybrid Scoring
          </p>
          <h2 className="text-3xl font-semibold tracking-tight leading-tight">
            Practice technical and behavioral interviews with transparent ML feedback.
          </h2>
          <div className="grid grid-cols-3 gap-3 pt-2">
            {[
              { label: 'STT Engine', value: 'Whisper' },
              { label: 'Pipeline', value: 'Kafka + Redis' },
              { label: 'Scoring', value: 'Rule + LLM' },
            ].map((item) => (
              <div
                key={item.label}
                className="p-3 rounded-lg border border-zinc-200 dark:border-zinc-800 bg-zinc-50/80 dark:bg-[#0b0b0e]"
              >
                <p className="text-[11px] font-mono text-zinc-500">{item.label}</p>
                <p className="text-xs font-semibold mt-1">{item.value}</p>
              </div>
            ))}
          </div>
        </div>

        <p className="text-xs text-zinc-500 font-mono">
          Observable speech metrics · Adaptive follow-ups · PDF reports
        </p>
      </div>

      {/* Right Auth Form */}
      <div className="flex items-center justify-center px-6 py-12">
        <div className="w-full max-w-sm space-y-6">
          <div className="space-y-1.5">
            <h1 className="text-2xl font-semibold tracking-tight">Welcome back</h1>
            <p className="text-sm text-zinc-500 dark:text-zinc-400">
              Sign in to access your interview workspace
            </p>
          </div>

          {error && (
            <div className="p-3 rounded-lg border border-red-500/30 bg-red-500/10 text-red-600 dark:text-red-400 text-xs">
              {error}
            </div>
          )}

          <form onSubmit={handleSubmit} className="space-y-4">
            <div>
              <label className="block text-xs font-medium text-zinc-700 dark:text-zinc-300 mb-1.5">
                Email address
              </label>
              <input
                type="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="you@example.com"
                className="w-full px-3.5 py-2.5 rounded-lg border border-zinc-300 dark:border-zinc-800 bg-white dark:bg-[#0b0b0d] text-sm focus:border-zinc-900 dark:focus:border-zinc-400 outline-none transition-colors"
              />
            </div>
            <div>
              <label className="block text-xs font-medium text-zinc-700 dark:text-zinc-300 mb-1.5">
                Password
              </label>
              <input
                type="password"
                required
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="••••••••"
                className="w-full px-3.5 py-2.5 rounded-lg border border-zinc-300 dark:border-zinc-800 bg-white dark:bg-[#0b0b0d] text-sm focus:border-zinc-900 dark:focus:border-zinc-400 outline-none transition-colors"
              />
            </div>
            <button
              type="submit"
              disabled={submitting}
              className="w-full py-2.5 rounded-lg bg-zinc-950 text-white dark:bg-white dark:text-black font-medium text-sm hover:opacity-90 disabled:opacity-50 flex items-center justify-center gap-2 transition-opacity"
            >
              {submitting ? 'Signing in...' : 'Sign In'}
              <ArrowRight className="w-4 h-4" />
            </button>
          </form>

          <button
            type="button"
            onClick={fillDemoAccount}
            className="w-full py-2 px-3 rounded-lg border border-zinc-200 dark:border-zinc-800 bg-white dark:bg-[#09090b] text-xs font-medium text-zinc-600 dark:text-zinc-300 hover:bg-zinc-100 dark:hover:bg-zinc-900 flex items-center justify-center gap-1.5 transition-colors"
          >
            <Sparkles className="w-3.5 h-3.5 text-emerald-500" />
            Fill Seeded Demo Credentials
          </button>

          <p className="text-center text-xs text-zinc-500">
            New to PrepMate?{' '}
            <Link to="/register" className="text-zinc-950 dark:text-white font-medium hover:underline">
              Create an account
            </Link>
          </p>
        </div>
      </div>
    </div>
  );
};
