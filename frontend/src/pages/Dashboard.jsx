import React, { useState, useEffect } from 'react';
import { useAuth } from '../context/AuthContext';
import { api } from '../services/api';
import DhasaLogo from '../components/DhasaLogo';
import {
  Camera,
  Search,
  Bot,
  ClipboardList,
  History,
  Settings,
  User,
  ArrowRight,
  ShieldCheck,
  LogOut,
} from 'lucide-react';

export default function Dashboard({ setActiveTab }) {
  const { user, logout } = useAuth();
  const [recentScans, setRecentScans] = useState([]);
  const [savedCharts, setSavedCharts] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    Promise.all([
      api.getScanHistory().catch(() => []),
      api.getDietCharts().catch(() => []),
    ])
      .then(([scans, charts]) => {
        setRecentScans(Array.isArray(scans) ? scans.slice(0, 4) : []);
        setSavedCharts(Array.isArray(charts) ? charts.slice(0, 4) : []);
      })
      .finally(() => setLoading(false));
  }, []);

  const quickActions = [
    {
      id: 'scanner',
      title: 'AI Food Scanner',
      desc: 'Capture with camera or upload meal photos for nutrition analysis.',
      icon: Camera,
      color: 'bg-emerald-500',
    },
    {
      id: 'explorer',
      title: 'Global Food Search',
      desc: 'Search Indian, Tamil, Asian, European, American & African foods.',
      icon: Search,
      color: 'bg-sky-500',
    },
    {
      id: 'assistant',
      title: 'DHASA AI Assistant',
      desc: 'Ask nutrition questions in English, Tamil (தமிழ்), or Tanglish.',
      icon: Bot,
      color: 'bg-violet-500',
    },
    {
      id: 'diet_charts',
      title: 'AI Diet Chart Generator',
      desc: 'Generate balanced daily meals with vegetarian & non-veg swaps.',
      icon: ClipboardList,
      color: 'bg-amber-500',
    },
  ];

  return (
    <div className="space-y-6 pb-12 max-w-6xl mx-auto">
      {/* Header Banner with Official Logo & Profile Summary */}
      <div className="rounded-3xl bg-slate-900 border border-slate-800 text-white p-6 sm:p-7 shadow-sm flex flex-col md:flex-row md:items-center justify-between gap-6">
        <div className="flex flex-col sm:flex-row sm:items-center gap-5">
          <div className="bg-black p-2 rounded-2xl border border-slate-800 shrink-0 self-start">
            <DhasaLogo className="h-20 w-auto" />
          </div>
          <div className="space-y-1.5">
            <div className="flex flex-wrap items-center gap-2">
              <h1 className="text-xl sm:text-2xl font-extrabold tracking-tight">
                Welcome, {user?.full_name}
              </h1>
              {user?.role === 'admin' && (
                <span className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full bg-emerald-500/20 text-emerald-300 border border-emerald-500/40 text-[11px] font-bold">
                  <ShieldCheck className="w-3 h-3" />
                  Admin
                </span>
              )}
            </div>
            <p className="text-xs sm:text-sm text-slate-300">
              {user?.email} &bull; User ID: <span className="font-mono text-emerald-400">#{user?.id}</span> &bull; Status:{' '}
              <span className="capitalize text-emerald-400 font-semibold">{user?.account_status || 'active'}</span>
            </p>
            <div className="flex flex-wrap items-center gap-2 pt-1">
              <button
                onClick={() => setActiveTab('profile')}
                className="px-3 py-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 text-xs font-bold inline-flex items-center gap-1.5"
              >
                <Settings className="w-3.5 h-3.5" />
                <span>Profile &amp; Settings</span>
              </button>
              <button
                onClick={logout}
                className="px-3 py-1.5 rounded-lg bg-slate-800 hover:bg-red-950/60 text-red-300 text-xs font-bold inline-flex items-center gap-1.5"
              >
                <LogOut className="w-3.5 h-3.5" />
                <span>Logout</span>
              </button>
            </div>
          </div>
        </div>
      </div>

      {/* Primary Feature Navigation */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        {quickActions.map((item) => {
          const Icon = item.icon;
          return (
            <button
              key={item.id}
              onClick={() => setActiveTab(item.id)}
              className="text-left bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 hover:border-brand-500 rounded-2xl p-5 shadow-sm transition-colors flex flex-col justify-between gap-4"
            >
              <div className="space-y-3">
                <div className={`w-10 h-10 rounded-xl ${item.color} text-white flex items-center justify-center`}>
                  <Icon className="w-5 h-5" />
                </div>
                <div>
                  <h3 className="font-extrabold text-sm text-slate-900 dark:text-white">{item.title}</h3>
                  <p className="text-xs text-slate-500 dark:text-slate-400 mt-1 leading-relaxed">{item.desc}</p>
                </div>
              </div>
              <span className="inline-flex items-center gap-1 text-xs font-bold text-brand-600 dark:text-brand-400">
                <span>Open</span>
                <ArrowRight className="w-3.5 h-3.5" />
              </span>
            </button>
          );
        })}
      </div>

      {/* Scan History & Saved Diet Charts Summary */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Recent Scan History */}
        <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-2xl p-5 shadow-sm space-y-4">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2">
              <History className="w-4 h-4 text-brand-500" />
              <h2 className="font-extrabold text-sm text-slate-900 dark:text-white">Recent Scan History</h2>
            </div>
            <button
              onClick={() => setActiveTab('scan_history')}
              className="text-xs font-bold text-brand-600 dark:text-brand-400 hover:underline"
            >
              View All
            </button>
          </div>

          {loading ? (
            <p className="text-xs text-slate-400 py-4">Loading scan history...</p>
          ) : recentScans.length === 0 ? (
            <div className="py-6 text-center space-y-2">
              <p className="text-xs text-slate-500">No food scans saved yet.</p>
              <button
                onClick={() => setActiveTab('scanner')}
                className="px-4 py-2 rounded-xl bg-brand-500 text-white text-xs font-bold"
              >
                Scan Your First Food
              </button>
            </div>
          ) : (
            <div className="space-y-2.5">
              {recentScans.map((scan) => (
                <div
                  key={scan.id}
                  className="p-3 rounded-xl bg-slate-50 dark:bg-slate-800/60 border border-slate-200/70 dark:border-slate-700/60 flex items-center justify-between gap-3"
                >
                  <div className="min-w-0">
                    <p className="text-xs font-bold text-slate-900 dark:text-white truncate">{scan.identified_food}</p>
                    <p className="text-[11px] text-slate-500">
                      {scan.serving_size_label} &bull; {Math.round((scan.confidence || 0) * 100)}% confidence
                    </p>
                  </div>
                  <div className="text-right shrink-0">
                    <p className="text-xs font-extrabold text-amber-600 dark:text-amber-400">{scan.calories} kcal</p>
                    <p className="text-[11px] font-bold text-emerald-600 dark:text-emerald-400">{scan.protein}g protein</p>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>

        {/* Saved Diet Charts */}
        <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-2xl p-5 shadow-sm space-y-4">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2">
              <ClipboardList className="w-4 h-4 text-brand-500" />
              <h2 className="font-extrabold text-sm text-slate-900 dark:text-white">Saved Diet Charts</h2>
            </div>
            <button
              onClick={() => setActiveTab('diet_charts')}
              className="text-xs font-bold text-brand-600 dark:text-brand-400 hover:underline"
            >
              Open Generator
            </button>
          </div>

          {loading ? (
            <p className="text-xs text-slate-400 py-4">Loading saved diet charts...</p>
          ) : savedCharts.length === 0 ? (
            <div className="py-6 text-center space-y-2">
              <p className="text-xs text-slate-500">No diet charts saved yet.</p>
              <button
                onClick={() => setActiveTab('diet_charts')}
                className="px-4 py-2 rounded-xl bg-brand-500 text-white text-xs font-bold"
              >
                Generate Balanced Diet Chart
              </button>
            </div>
          ) : (
            <div className="space-y-2.5">
              {savedCharts.map((chart) => (
                <div
                  key={chart.id}
                  onClick={() => setActiveTab('diet_charts')}
                  className="p-3 rounded-xl bg-slate-50 dark:bg-slate-800/60 border border-slate-200/70 dark:border-slate-700/60 flex items-center justify-between gap-3 cursor-pointer hover:border-brand-500"
                >
                  <div className="min-w-0">
                    <p className="text-xs font-bold text-slate-900 dark:text-white truncate">{chart.title}</p>
                    <p className="text-[11px] text-slate-500 capitalize">
                      {chart.dietary_preference} &bull; {chart.region_style}
                    </p>
                  </div>
                  <span className="text-xs font-bold text-brand-600 dark:text-brand-400 shrink-0">View</span>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>

      {/* Account Summary Strip */}
      <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-2xl p-5 shadow-sm flex flex-wrap items-center justify-between gap-4">
        <div className="flex items-center gap-3">
          <div className="w-9 h-9 rounded-xl bg-brand-100 dark:bg-brand-950 text-brand-700 dark:text-brand-300 flex items-center justify-center">
            <User className="w-4 h-4" />
          </div>
          <div>
            <p className="text-xs font-bold text-slate-900 dark:text-white">Account Preferences</p>
            <p className="text-[11px] text-slate-500">
              Diet: <span className="capitalize font-semibold">{user?.dietary_preference}</span> &bull; Cuisine:{' '}
              <span className="font-semibold">{user?.preferred_cuisine}</span> &bull; Registered:{' '}
              {user?.created_at ? new Date(user.created_at).toLocaleDateString() : 'Active'}
            </p>
          </div>
        </div>
        <button
          onClick={() => setActiveTab('profile')}
          className="px-4 py-2 rounded-xl border border-slate-200 dark:border-slate-700 text-xs font-bold hover:bg-slate-50 dark:hover:bg-slate-800"
        >
          Update Settings
        </button>
      </div>
    </div>
  );
}
