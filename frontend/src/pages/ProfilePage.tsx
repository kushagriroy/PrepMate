import React from 'react';
import { Layout } from '../components/Layout';
import { useAuth } from '../context/AuthContext';
import { useTheme } from '../context/ThemeContext';

export const ProfilePage: React.FC = () => {
  const { user, logout } = useAuth();
  const { theme, toggleTheme } = useTheme();

  return (
    <Layout>
      <div className="max-w-xl mx-auto space-y-6">
        <div className="pb-3 border-b border-zinc-200 dark:border-zinc-900">
          <p className="font-mono text-[11px] uppercase tracking-wider text-zinc-500">Account</p>
          <h1 className="text-2xl font-semibold tracking-tight mt-0.5">Profile & Appearance</h1>
        </div>

        <div className="p-6 rounded-xl bg-white dark:bg-[#09090b] border border-zinc-200 dark:border-zinc-900 space-y-4">
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <p className="font-mono text-[11px] uppercase text-zinc-500">Full Name</p>
              <p className="text-sm font-medium mt-0.5">{user?.name}</p>
            </div>
            <div>
              <p className="font-mono text-[11px] uppercase text-zinc-500">Email</p>
              <p className="text-sm font-medium mt-0.5">{user?.email}</p>
            </div>
            <div>
              <p className="font-mono text-[11px] uppercase text-zinc-500">Role</p>
              <p className="text-sm font-medium capitalize mt-0.5">{user?.role}</p>
            </div>
            <div>
              <p className="font-mono text-[11px] uppercase text-zinc-500">Member Since</p>
              <p className="text-sm font-mono mt-0.5">
                {user?.created_at ? new Date(user.created_at).toLocaleDateString() : '—'}
              </p>
            </div>
          </div>

          <div className="pt-4 border-t border-zinc-200 dark:border-zinc-900 flex items-center justify-between">
            <button
              onClick={toggleTheme}
              className="px-3.5 py-2 rounded-lg border border-zinc-300 dark:border-zinc-800 text-xs font-medium hover:bg-zinc-100 dark:hover:bg-zinc-900"
            >
              Switch to {theme === 'dark' ? 'Light' : 'Obsidian Dark'} Theme
            </button>
            <button
              onClick={logout}
              className="px-3.5 py-2 rounded-lg border border-red-500/30 bg-red-500/10 text-red-500 text-xs font-medium hover:bg-red-500/20"
            >
              Sign Out
            </button>
          </div>
        </div>
      </div>
    </Layout>
  );
};
