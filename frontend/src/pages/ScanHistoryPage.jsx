import React, { useState, useEffect } from 'react';
import { api } from '../services/api';
import { History, Trash2, Bot, Camera, CheckCircle2 } from 'lucide-react';

export default function ScanHistoryPage({ setActiveTab, onAskAssistant }) {
  const [scans, setScans] = useState([]);
  const [loading, setLoading] = useState(true);

  const loadHistory = async () => {
    setLoading(true);
    try {
      const data = await api.getScanHistory();
      setScans(Array.isArray(data) ? data : []);
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadHistory();
  }, []);

  const handleDelete = async (id) => {
    try {
      await api.deleteScanHistory(id);
      setScans((prev) => prev.filter((s) => s.id !== id));
    } catch (err) {
      alert('Failed to delete scan: ' + err.message);
    }
  };

  return (
    <div className="space-y-6 pb-16 max-w-5xl mx-auto">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div className="space-y-1">
          <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-brand-100 dark:bg-brand-950 text-brand-700 dark:text-brand-300 text-xs font-bold">
            <History className="w-3.5 h-3.5" />
            <span>Saved Food Scans</span>
          </div>
          <h1 className="text-2xl font-extrabold text-slate-900 dark:text-white">Scan History</h1>
          <p className="text-xs sm:text-sm text-slate-500">
            Review previously scanned foods, nutrition results, and ask DHASA AI follow-up questions.
          </p>
        </div>

        <button
          onClick={() => setActiveTab('scanner')}
          className="px-4 py-2.5 rounded-xl bg-brand-500 hover:bg-brand-600 text-white text-xs font-bold inline-flex items-center gap-2"
        >
          <Camera className="w-4 h-4" />
          <span>New Food Scan</span>
        </button>
      </div>

      {loading ? (
        <div className="py-16 text-center text-xs text-slate-400">Loading scan history...</div>
      ) : scans.length === 0 ? (
        <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-2xl p-10 text-center space-y-3">
          <History className="w-10 h-10 text-slate-300 mx-auto" />
          <p className="text-sm font-bold text-slate-700 dark:text-slate-300">No scans recorded yet</p>
          <button
            onClick={() => setActiveTab('scanner')}
            className="px-5 py-2.5 rounded-xl bg-brand-500 text-white text-xs font-bold"
          >
            Open AI Food Scanner
          </button>
        </div>
      ) : (
        <div className="space-y-3">
          {scans.map((scan) => (
            <div
              key={scan.id}
              className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-2xl p-4 sm:p-5 shadow-sm flex flex-col sm:flex-row sm:items-center justify-between gap-4"
            >
              <div className="space-y-1.5 min-w-0">
                <div className="flex flex-wrap items-center gap-2">
                  <h3 className="font-extrabold text-sm text-slate-900 dark:text-white">{scan.identified_food}</h3>
                  <span className="px-2 py-0.5 rounded-full bg-slate-100 dark:bg-slate-800 text-[10px] font-bold text-slate-600 dark:text-slate-300">
                    {scan.serving_size_label}
                  </span>
                  {scan.is_corrected && (
                    <span className="px-2 py-0.5 rounded-full bg-emerald-100 dark:bg-emerald-950 text-emerald-700 dark:text-emerald-300 text-[10px] font-bold inline-flex items-center gap-1">
                      <CheckCircle2 className="w-3 h-3" />
                      Confirmed
                    </span>
                  )}
                </div>
                <div className="flex flex-wrap gap-3 text-xs font-semibold text-slate-600 dark:text-slate-400">
                  <span className="text-amber-600 dark:text-amber-400 font-bold">{scan.calories} kcal</span>
                  <span className="text-emerald-600 dark:text-emerald-400 font-bold">{scan.protein}g Protein</span>
                  <span>{scan.carbs}g Carbs</span>
                  <span>{scan.fats}g Fat (Sat: {scan.saturated_fat || 0}g)</span>
                  <span>{scan.fiber}g Fiber</span>
                </div>
                <p className="text-[11px] text-slate-400">
                  Scanned: {scan.scanned_at ? new Date(scan.scanned_at).toLocaleString() : 'Recently'} &bull; Confidence:{' '}
                  {Math.round((scan.confidence || 0) * 100)}%
                </p>
              </div>

              <div className="flex items-center gap-2 shrink-0">
                {onAskAssistant && (
                  <button
                    onClick={() => onAskAssistant(scan.id)}
                    className="px-3 py-2 rounded-xl bg-brand-50 dark:bg-brand-950/60 text-brand-700 dark:text-brand-300 text-xs font-bold inline-flex items-center gap-1.5"
                  >
                    <Bot className="w-3.5 h-3.5" />
                    <span>Ask AI</span>
                  </button>
                )}
                <button
                  onClick={() => handleDelete(scan.id)}
                  className="p-2 rounded-xl text-slate-400 hover:text-red-500 hover:bg-red-50 dark:hover:bg-red-950/40"
                  aria-label="Delete scan"
                >
                  <Trash2 className="w-4 h-4" />
                </button>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
