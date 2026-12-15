import React from 'react';

const CONFIG: Record<string, { dot: string; badge: string }> = {
  completed: {
    dot: 'bg-emerald-500',
    badge: 'text-emerald-700 bg-emerald-500/10 border-emerald-500/20 dark:text-emerald-400',
  },
  in_progress: {
    dot: 'bg-sky-500',
    badge: 'text-sky-700 bg-sky-500/10 border-sky-500/20 dark:text-sky-400',
  },
  submitted: {
    dot: 'bg-indigo-500',
    badge: 'text-indigo-700 bg-indigo-500/10 border-indigo-500/20 dark:text-indigo-400',
  },
  processing: {
    dot: 'bg-amber-500 animate-pulse',
    badge: 'text-amber-700 bg-amber-500/10 border-amber-500/20 dark:text-amber-400',
  },
  created: {
    dot: 'bg-zinc-400',
    badge: 'text-zinc-600 bg-zinc-500/10 border-zinc-500/20 dark:text-zinc-400',
  },
  failed: {
    dot: 'bg-red-500',
    badge: 'text-red-700 bg-red-500/10 border-red-500/20 dark:text-red-400',
  },
  dead_lettered: {
    dot: 'bg-red-500',
    badge: 'text-red-700 bg-red-500/10 border-red-500/20 dark:text-red-400',
  },
};

export const StatusBadge: React.FC<{ status: string }> = ({ status }) => {
  const cfg = CONFIG[status] || CONFIG.created;
  return (
    <span
      className={`inline-flex items-center gap-1.5 px-2 py-0.5 rounded-md border text-[11px] font-medium capitalize ${cfg.badge}`}
    >
      <span className={`w-1.5 h-1.5 rounded-full ${cfg.dot}`} />
      {status.replace('_', ' ')}
    </span>
  );
};
