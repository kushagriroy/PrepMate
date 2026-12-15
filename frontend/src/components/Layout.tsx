import React from 'react';
import { Link, useLocation, useNavigate } from 'react-router-dom';
import {
  Activity,
  Clock,
  Command,
  LayoutGrid,
  LogOut,
  Moon,
  Plus,
  Sun,
  User as UserIcon,
} from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { useTheme } from '../context/ThemeContext';

const navItems = [
  { to: '/dashboard', label: 'Overview', icon: LayoutGrid },
  { to: '/interviews/new', label: 'New Session', icon: Plus },
  { to: '/history', label: 'History', icon: Clock },
  { to: '/analytics', label: 'Analytics', icon: Activity },
  { to: '/profile', label: 'Settings', icon: UserIcon },
];

export const Layout: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const { user, logout } = useAuth();
  const { theme, toggleTheme } = useTheme();
  const location = useLocation();
  const navigate = useNavigate();

  const handleLogout = async () => {
    await logout();
    navigate('/login');
  };

  const initials = (user?.name || 'C')
    .split(' ')
    .map((p) => p[0])
    .join('')
    .slice(0, 2)
    .toUpperCase();

  return (
    <div className="min-h-screen flex bg-zinc-50 dark:bg-black text-zinc-950 dark:text-zinc-100">
      {/* Sidebar */}
      <aside className="hidden md:flex md:w-60 md:flex-col border-r border-zinc-200 dark:border-zinc-900 bg-white dark:bg-[#050506]">
        <div className="h-14 flex items-center justify-between px-5 border-b border-zinc-200 dark:border-zinc-900">
          <Link to="/dashboard" className="flex items-center gap-2.5 group">
            <div className="w-7 h-7 rounded-md bg-zinc-950 dark:bg-white text-white dark:text-black flex items-center justify-center">
              <Command className="w-3.5 h-3.5" />
            </div>
            <div className="flex items-baseline gap-1.5">
              <span className="font-semibold text-sm tracking-tight">PrepMate</span>
              <span className="font-mono text-[10px] text-zinc-400 dark:text-zinc-500">v1</span>
            </div>
          </Link>
        </div>

        <div className="px-3 pt-4 pb-2">
          <Link
            to="/interviews/new"
            className="w-full flex items-center justify-center gap-2 px-3 py-2 rounded-lg bg-zinc-950 text-white dark:bg-white dark:text-black text-xs font-medium hover:opacity-90 transition-opacity"
          >
            <Plus className="w-3.5 h-3.5" />
            Start Mock Interview
          </Link>
        </div>

        <nav className="flex-1 px-3 py-2 space-y-0.5">
          <p className="px-2.5 pb-1.5 text-[10px] font-mono uppercase tracking-wider text-zinc-400 dark:text-zinc-600">
            Workspace
          </p>
          {navItems.map(({ to, label, icon: Icon }) => {
            const active = location.pathname === to;
            return (
              <Link
                key={to}
                to={to}
                className={`relative flex items-center gap-2.5 px-2.5 py-2 rounded-md text-[13px] font-medium transition-colors ${
                  active
                    ? 'bg-zinc-100 text-zinc-950 dark:bg-zinc-900 dark:text-white'
                    : 'text-zinc-600 hover:text-zinc-950 hover:bg-zinc-100/70 dark:text-zinc-400 dark:hover:text-zinc-100 dark:hover:bg-zinc-900/50'
                }`}
              >
                <Icon className={`w-4 h-4 ${active ? 'text-zinc-950 dark:text-white' : 'text-zinc-400 dark:text-zinc-500'}`} />
                {label}
              </Link>
            );
          })}
        </nav>

        <div className="p-3 border-t border-zinc-200 dark:border-zinc-900 space-y-2">
          <button
            onClick={toggleTheme}
            className="w-full flex items-center justify-between px-2.5 py-1.5 rounded-md text-xs text-zinc-600 dark:text-zinc-400 hover:bg-zinc-100 dark:hover:bg-zinc-900 transition-colors"
          >
            <span>{theme === 'dark' ? 'Switch to Light' : 'Obsidian Dark'}</span>
            {theme === 'dark' ? <Sun className="w-3.5 h-3.5" /> : <Moon className="w-3.5 h-3.5" />}
          </button>

          <div className="flex items-center justify-between gap-2 px-2 py-2 rounded-lg bg-zinc-100/80 dark:bg-zinc-900/70 border border-zinc-200/70 dark:border-zinc-800/80">
            <div className="flex items-center gap-2.5 min-w-0">
              <div className="w-7 h-7 rounded-full bg-zinc-900 dark:bg-zinc-800 text-white text-[11px] font-mono font-semibold flex items-center justify-center shrink-0">
                {initials}
              </div>
              <div className="min-w-0">
                <p className="text-xs font-medium truncate">{user?.name}</p>
                <p className="text-[11px] text-zinc-500 dark:text-zinc-500 truncate">{user?.email}</p>
              </div>
            </div>
            <button
              onClick={handleLogout}
              title="Sign Out"
              className="p-1.5 rounded-md text-zinc-400 hover:text-red-500 hover:bg-zinc-200/60 dark:hover:bg-zinc-800 transition-colors shrink-0"
            >
              <LogOut className="w-3.5 h-3.5" />
            </button>
          </div>
        </div>
      </aside>

      {/* Main Content */}
      <div className="flex-1 flex flex-col min-w-0">
        <header className="md:hidden h-14 flex items-center justify-between px-4 border-b border-zinc-200 dark:border-zinc-900 bg-white dark:bg-black">
          <Link to="/dashboard" className="font-semibold text-sm flex items-center gap-2">
            <span className="w-6 h-6 rounded bg-zinc-950 dark:bg-white text-white dark:text-black flex items-center justify-center">
              <Command className="w-3.5 h-3.5" />
            </span>
            PrepMate
          </Link>
          <div className="flex items-center gap-2">
            <button
              onClick={toggleTheme}
              className="p-2 rounded-md border border-zinc-200 dark:border-zinc-800"
            >
              {theme === 'dark' ? <Sun className="w-4 h-4" /> : <Moon className="w-4 h-4" />}
            </button>
            <Link
              to="/interviews/new"
              className="text-xs px-3 py-1.5 bg-zinc-950 text-white dark:bg-white dark:text-black rounded-md font-medium"
            >
              New
            </Link>
          </div>
        </header>

        <main className="flex-1 p-5 md:p-8 max-w-6xl w-full mx-auto">{children}</main>
      </div>
    </div>
  );
};
