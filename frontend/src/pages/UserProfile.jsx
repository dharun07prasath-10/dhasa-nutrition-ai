import React, { useState, useEffect } from 'react';
import { useAuth } from '../context/AuthContext';
import { api } from '../services/api';
import { Settings, CheckCircle2, User, LogOut } from 'lucide-react';

export default function UserProfile() {
  const { user, updateUser, logout } = useAuth();
  const [fullName, setFullName] = useState('');
  const [calorieTarget, setCalorieTarget] = useState(2200);
  const [proteinTarget, setProteinTarget] = useState(110);
  const [budget, setBudget] = useState(180);
  const [dietaryPref, setDietaryPref] = useState('all');
  const [cuisine, setCuisine] = useState('South Indian & Tamil');
  const [allergies, setAllergies] = useState('');
  const [saving, setSaving] = useState(false);
  const [notice, setNotice] = useState(null);

  useEffect(() => {
    if (user) {
      setFullName(user.full_name || '');
      setCalorieTarget(user.daily_calorie_target || 2200);
      setProteinTarget(user.daily_protein_target || 110);
      setBudget(user.daily_budget_inr || 180);
      setDietaryPref(user.dietary_preference || 'all');
      setCuisine(user.preferred_cuisine || 'South Indian & Tamil');
      setAllergies(user.allergies || '');
    }
  }, [user]);

  const handleSave = async (e) => {
    e.preventDefault();
    setSaving(true);
    setNotice(null);
    try {
      const updated = await api.updateProfile({
        full_name: fullName,
        daily_calorie_target: parseFloat(calorieTarget),
        daily_protein_target: parseFloat(proteinTarget),
        daily_budget_inr: parseFloat(budget),
        dietary_preference: dietaryPref,
        preferred_cuisine: cuisine,
        allergies: allergies,
      });
      updateUser(updated);
      setNotice('Profile & nutrition settings updated successfully!');
      setTimeout(() => setNotice(null), 3000);
    } catch (err) {
      setNotice('Error updating profile: ' + err.message);
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="space-y-6 pb-16 max-w-3xl mx-auto">
      <div className="space-y-1">
        <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-brand-100 dark:bg-brand-950 text-brand-700 dark:text-brand-300 text-xs font-bold">
          <Settings className="w-3.5 h-3.5" />
          <span>Profile &amp; Settings</span>
        </div>
        <h1 className="text-2xl sm:text-3xl font-extrabold text-slate-900 dark:text-white">
          Account Profile &amp; Preferences
        </h1>
      </div>

      {/* Account Information Card */}
      <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-2xl p-5 shadow-sm grid grid-cols-1 sm:grid-cols-2 gap-3 text-xs">
        <div className="flex items-center gap-2.5 sm:col-span-2 pb-2 border-b border-slate-100 dark:border-slate-800">
          <User className="w-4 h-4 text-brand-500" />
          <span className="font-extrabold text-sm">Account Details</span>
        </div>
        <div><span className="text-slate-500">User ID:</span> <strong className="font-mono">#{user?.id}</strong></div>
        <div><span className="text-slate-500">Email:</span> <strong>{user?.email}</strong></div>
        <div><span className="text-slate-500">Role:</span> <strong className="capitalize">{user?.role}</strong></div>
        <div><span className="text-slate-500">Status:</span> <strong className="capitalize text-emerald-600">{user?.account_status}</strong></div>
        <div><span className="text-slate-500">Registered:</span> <strong>{user?.created_at ? new Date(user.created_at).toLocaleDateString() : '-'}</strong></div>
        <div><span className="text-slate-500">Last Login:</span> <strong>{user?.last_login ? new Date(user.last_login).toLocaleString() : 'Active session'}</strong></div>
      </div>

      <form onSubmit={handleSave} className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-2xl p-6 shadow-sm space-y-5">
        <div className="space-y-1.5">
          <label className="text-xs font-bold uppercase tracking-wider text-slate-500">Full Name</label>
          <input
            type="text"
            value={fullName}
            onChange={(e) => setFullName(e.target.value)}
            className="w-full px-4 py-2.5 rounded-xl bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 text-xs font-bold"
          />
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
          <div className="space-y-1.5">
            <label className="text-xs font-bold uppercase tracking-wider text-emerald-600">Protein Target (g)</label>
            <input
              type="number"
              value={proteinTarget}
              onChange={(e) => setProteinTarget(e.target.value)}
              className="w-full px-4 py-2.5 rounded-xl bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 text-sm font-extrabold"
            />
          </div>

          <div className="space-y-1.5">
            <label className="text-xs font-bold uppercase tracking-wider text-amber-600">Daily Calories (kcal)</label>
            <input
              type="number"
              value={calorieTarget}
              onChange={(e) => setCalorieTarget(e.target.value)}
              className="w-full px-4 py-2.5 rounded-xl bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 text-sm font-extrabold"
            />
          </div>

          <div className="space-y-1.5">
            <label className="text-xs font-bold uppercase tracking-wider text-sky-600">Daily Budget (₹)</label>
            <input
              type="number"
              value={budget}
              onChange={(e) => setBudget(e.target.value)}
              className="w-full px-4 py-2.5 rounded-xl bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 text-sm font-extrabold"
            />
          </div>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <div className="space-y-1.5">
            <label className="text-xs font-bold uppercase tracking-wider text-slate-500">Dietary Pattern</label>
            <select
              value={dietaryPref}
              onChange={(e) => setDietaryPref(e.target.value)}
              className="w-full px-3.5 py-2.5 rounded-xl bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 text-xs font-bold"
            >
              <option value="all">Any / Balanced</option>
              <option value="vegetarian">Vegetarian</option>
              <option value="vegan">Vegan</option>
              <option value="egg-based">Eggetarian</option>
              <option value="non-vegetarian">Non-Vegetarian</option>
            </select>
          </div>

          <div className="space-y-1.5">
            <label className="text-xs font-bold uppercase tracking-wider text-slate-500">Preferred Cuisine</label>
            <select
              value={cuisine}
              onChange={(e) => setCuisine(e.target.value)}
              className="w-full px-3.5 py-2.5 rounded-xl bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 text-xs font-bold"
            >
              <option value="South Indian & Tamil">South Indian &amp; Tamil Style</option>
              <option value="Pan-Indian">Pan-Indian</option>
              <option value="North Indian">North Indian</option>
              <option value="Global Balanced">Global Balanced</option>
            </select>
          </div>
        </div>

        <div className="space-y-1.5">
          <label className="text-xs font-bold uppercase tracking-wider text-slate-500">
            Allergies &amp; Restrictions
          </label>
          <input
            type="text"
            value={allergies}
            onChange={(e) => setAllergies(e.target.value)}
            placeholder="e.g. Peanuts, Lactose, Gluten, Soy"
            className="w-full px-4 py-2.5 rounded-xl bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 text-xs font-bold"
          />
        </div>

        {notice && (
          <div className="p-3 rounded-xl bg-emerald-50 dark:bg-emerald-950/60 border border-emerald-200 dark:border-emerald-800 text-emerald-700 dark:text-emerald-300 text-xs font-bold flex items-center gap-2">
            <CheckCircle2 className="w-4 h-4" />
            <span>{notice}</span>
          </div>
        )}

        <div className="flex flex-wrap justify-between items-center gap-3 pt-4 border-t border-slate-100 dark:border-slate-800">
          <button
            type="button"
            onClick={logout}
            className="px-4 py-2.5 rounded-xl border border-red-200 dark:border-red-900 text-red-600 dark:text-red-400 text-xs font-bold inline-flex items-center gap-1.5"
          >
            <LogOut className="w-3.5 h-3.5" />
            <span>Logout</span>
          </button>

          <button
            type="submit"
            disabled={saving}
            className="px-6 py-2.5 rounded-xl bg-brand-500 hover:bg-brand-600 text-white font-extrabold text-xs sm:text-sm"
          >
            {saving ? 'Updating...' : 'Save Settings'}
          </button>
        </div>
      </form>
    </div>
  );
}
