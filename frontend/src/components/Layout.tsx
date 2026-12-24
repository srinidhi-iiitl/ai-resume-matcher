import React, { useState } from 'react'
import { NavLink, Outlet, Link } from 'react-router-dom'
import {
  BarChart3,
  Bot,
  Briefcase,
  Compass,
  FileCheck2,
  FileEdit,
  FileText,
  GitCompare,
  History,
  LayoutDashboard,
  Menu,
  MessageSquareCode,
  Moon,
  Settings,
  Sparkles,
  Sun,
  Target,
  User,
  X,
} from 'lucide-react'
import { useTheme } from '../context/ThemeContext'
import { useAuth } from '../context/AuthContext'
import { ResAiLogo } from './Logo'

const NAV_ITEMS = [
  { to: '/dashboard', label: 'Dashboard', icon: LayoutDashboard },
  { to: '/analyze', label: 'Analyze Resume', icon: FileCheck2 },
  { to: '/skills', label: 'Skill Gap', icon: Target },
  { to: '/optimizer', label: 'AI Optimizer', icon: Sparkles },
  { to: '/editor', label: 'Resume Editor', icon: FileEdit },
  { to: '/assistant', label: 'AI Assistant', icon: Bot },
  { to: '/interview', label: 'Interview Prep', icon: MessageSquareCode },
  { to: '/career', label: 'Career & Multi-JD', icon: Compass },
  { to: '/jobs', label: 'Job Discovery', icon: Briefcase },
  { to: '/cover-letter', label: 'Cover Letter', icon: FileText },
  { to: '/compare', label: 'Compare Versions', icon: GitCompare },
  { to: '/history', label: 'History', icon: History },
]

const BOTTOM_ITEMS = [
  { to: '/profile', label: 'Profile & Privacy', icon: User },
  { to: '/settings', label: 'Settings', icon: Settings },
]

export function AppLayout() {
  const [mobileOpen, setMobileOpen] = useState(false)
  const { theme, toggleTheme } = useTheme()
  const { user, logout } = useAuth()

  const sidebarContent = (
    <div className="flex flex-col h-full">
      <div className="px-5 py-5 border-b border-slate-200 dark:border-slate-800 flex items-center justify-between">
        <Link to="/" className="flex items-center gap-2.5">
          <ResAiLogo size={32} />
          <div>
            <div className="text-sm font-bold leading-none">ResAi 2.0</div>
            <div className="text-[11px] text-slate-500 dark:text-slate-400 mt-0.5">Resume Intelligence</div>
          </div>
        </Link>
        <button
          onClick={() => setMobileOpen(false)}
          className="lg:hidden p-1.5 rounded-lg hover:bg-slate-100 dark:hover:bg-slate-800"
          aria-label="Close menu"
        >
          <X className="w-5 h-5" />
        </button>
      </div>

      <nav className="flex-1 px-3 py-4 space-y-1 overflow-y-auto" aria-label="Main navigation">
        {NAV_ITEMS.map(({ to, label, icon: Icon }) => (
          <NavLink
            key={to}
            to={to}
            onClick={() => setMobileOpen(false)}
            className={({ isActive }) =>
              `flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium transition-colors ${
                isActive
                  ? 'bg-brand-50 text-brand-700 dark:bg-brand-600/15 dark:text-brand-400'
                  : 'text-slate-600 dark:text-slate-400 hover:bg-slate-100 dark:hover:bg-slate-800/70 hover:text-slate-900 dark:hover:text-slate-100'
              }`
            }
          >
            <Icon className="w-4 h-4 shrink-0" />
            <span>{label}</span>
          </NavLink>
        ))}

        <div className="pt-4 mt-4 border-t border-slate-200 dark:border-slate-800 space-y-1">
          {BOTTOM_ITEMS.map(({ to, label, icon: Icon }) => (
            <NavLink
              key={to}
              to={to}
              onClick={() => setMobileOpen(false)}
              className={({ isActive }) =>
                `flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium transition-colors ${
                  isActive
                    ? 'bg-brand-50 text-brand-700 dark:bg-brand-600/15 dark:text-brand-400'
                    : 'text-slate-600 dark:text-slate-400 hover:bg-slate-100 dark:hover:bg-slate-800/70 hover:text-slate-900 dark:hover:text-slate-100'
                }`
              }
            >
              <Icon className="w-4 h-4 shrink-0" />
              <span>{label}</span>
            </NavLink>
          ))}
        </div>
      </nav>

      <div className="p-4 border-t border-slate-200 dark:border-slate-800">
        {user ? (
          <div className="flex items-center justify-between gap-2">
            <div className="min-w-0">
              <p className="text-xs font-semibold truncate">{user.full_name}</p>
              <p className="text-[11px] text-slate-500 truncate">{user.email}</p>
            </div>
            <button onClick={logout} className="text-xs text-slate-500 hover:text-rose-600 shrink-0 font-medium">
              Sign out
            </button>
          </div>
        ) : (
          <div className="flex items-center justify-between">
            <span className="inline-flex items-center gap-1.5 text-xs text-slate-500">
              <Briefcase className="w-3.5 h-3.5" /> Guest mode
            </span>
            <Link to="/profile" className="text-xs font-semibold text-brand-600 hover:underline">
              Sign in
            </Link>
          </div>
        )}
      </div>
    </div>
  )

  return (
    <div className="min-h-screen flex bg-slate-50 dark:bg-slate-950">
      {/* Desktop sidebar */}
      <aside className="hidden lg:flex lg:w-64 lg:flex-col lg:fixed lg:inset-y-0 bg-white dark:bg-slate-900 border-r border-slate-200 dark:border-slate-800 z-30">
        {sidebarContent}
      </aside>

      {/* Mobile drawer */}
      {mobileOpen && (
        <div className="fixed inset-0 z-50 lg:hidden flex">
          <div className="fixed inset-0 bg-slate-900/50" onClick={() => setMobileOpen(false)} />
          <aside className="relative w-64 max-w-full bg-white dark:bg-slate-900 h-full shadow-xl">
            {sidebarContent}
          </aside>
        </div>
      )}

      {/* Main content */}
      <div className="flex-1 lg:pl-64 flex flex-col min-w-0">
        <header className="sticky top-0 z-20 h-14 bg-white/90 dark:bg-slate-900/90 backdrop-blur border-b border-slate-200 dark:border-slate-800 px-4 sm:px-6 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <button
              onClick={() => setMobileOpen(true)}
              className="lg:hidden p-1.5 rounded-lg hover:bg-slate-100 dark:hover:bg-slate-800"
              aria-label="Open menu"
            >
              <Menu className="w-5 h-5" />
            </button>
            <div className="hidden sm:flex items-center gap-2 text-xs text-slate-500 dark:text-slate-400">
              <BarChart3 className="w-4 h-4 text-brand-600" />
              <span>Analyze Smarter. Improve Faster. Build Your Career.</span>
            </div>
          </div>

          <div className="flex items-center gap-2">
            <button
              onClick={toggleTheme}
              className="p-2 rounded-lg text-slate-600 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-slate-800 transition-colors"
              aria-label="Toggle color theme"
            >
              {theme === 'dark' ? <Sun className="w-4 h-4" /> : <Moon className="w-4 h-4" />}
            </button>
            <Link to="/analyze" className="btn-primary py-1.5 px-3 text-xs">
              New Analysis
            </Link>
          </div>
        </header>

        <main className="flex-1 p-4 sm:p-6 lg:p-8 max-w-7xl w-full mx-auto">
          <Outlet />
        </main>
      </div>
    </div>
  )
}
