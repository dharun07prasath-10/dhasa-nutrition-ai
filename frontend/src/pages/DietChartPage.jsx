import React, { useState, useEffect } from 'react';
import { api } from '../services/api';
import {
  ClipboardList,
  RefreshCw,
  Save,
  Trash2,
  Sparkles,
  CheckCircle2,
  ShieldCheck,
} from 'lucide-react';

export default function DietChartPage() {
  const [dietaryPreference, setDietaryPreference] = useState('all');
  const [regionStyle, setRegionStyle] = useState('South Indian & Tamil');
  const [budgetTier, setBudgetTier] = useState('affordable');
  const [targetCalories, setTargetCalories] = useState(2000);
  const [targetProtein, setTargetProtein] = useState(90);

  const [chart, setChart] = useState(null);
  const [savedCharts, setSavedCharts] = useState([]);
  const [loading, setLoading] = useState(false);
  const [replacingSlot, setReplacingSlot] = useState(null);
  const [notice, setNotice] = useState('');

  const loadSaved = async () => {
    try {
      const rows = await api.getDietCharts();
      setSavedCharts(Array.isArray(rows) ? rows : []);
    } catch {
      // ignore
    }
  };

  useEffect(() => {
    loadSaved();
  }, []);

  const handleGenerate = async () => {
    setLoading(true);
    setNotice('');
    try {
      const data = await api.generateDietChart({
        dietary_preference: dietaryPreference,
        region_style: regionStyle,
        budget_tier: budgetTier,
        target_calories: Number(targetCalories) || 2000,
        target_protein: Number(targetProtein) || 90,
      });
      setChart(data);
    } catch (err) {
      setNotice('Failed to generate diet chart: ' + err.message);
    } finally {
      setLoading(false);
    }
  };

  const handleReplaceMeal = async (slotName, currentFoodName) => {
    if (!chart) return;
    setReplacingSlot(slotName);
    try {
      const replacement = await api.replaceDietChartMeal({
        slot: slotName,
        current_food_name: currentFoodName,
        dietary_preference: chart.dietary_preference,
        region_style: chart.region_style,
        budget_tier: chart.budget_tier,
        exclude_names: chart.meals.map((m) => m.name),
      });

      const updatedMeals = chart.meals.map((m) => (m.slot === slotName ? replacement : m));
      setChart({
        ...chart,
        meals: updatedMeals,
        total_calories: Number(updatedMeals.reduce((s, m) => s + m.calories, 0).toFixed(1)),
        total_protein: Number(updatedMeals.reduce((s, m) => s + m.protein, 0).toFixed(1)),
        total_carbs: Number(updatedMeals.reduce((s, m) => s + m.carbs, 0).toFixed(1)),
        total_fats: Number(updatedMeals.reduce((s, m) => s + m.fats, 0).toFixed(1)),
        total_fiber: Number(updatedMeals.reduce((s, m) => s + m.fiber, 0).toFixed(1)),
        total_cost_inr: Number(updatedMeals.reduce((s, m) => s + m.cost_inr, 0).toFixed(1)),
      });
    } catch (err) {
      setNotice('Could not replace meal: ' + err.message);
    } finally {
      setReplacingSlot(null);
    }
  };

  const handleSaveChart = async () => {
    if (!chart) return;
    try {
      await api.saveDietChart({
        title: chart.title,
        dietary_preference: chart.dietary_preference,
        region_style: chart.region_style,
        budget_tier: chart.budget_tier,
        target_calories: Number(targetCalories) || 2000,
        target_protein: Number(targetProtein) || 90,
        chart_data: chart,
      });
      setNotice('Diet chart saved to your profile!');
      loadSaved();
    } catch (err) {
      setNotice('Save failed: ' + err.message);
    }
  };

  const handleDeleteSaved = async (id) => {
    try {
      await api.deleteDietChart(id);
      setSavedCharts((prev) => prev.filter((c) => c.id !== id));
    } catch (err) {
      setNotice('Delete failed: ' + err.message);
    }
  };

  return (
    <div className="space-y-6 pb-16 max-w-6xl mx-auto">
      <div className="space-y-1">
        <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-brand-100 dark:bg-brand-950 text-brand-700 dark:text-brand-300 text-xs font-bold">
          <ClipboardList className="w-3.5 h-3.5" />
          <span>Balanced Nutrition Planner</span>
        </div>
        <h1 className="text-2xl sm:text-3xl font-extrabold text-slate-900 dark:text-white">
          AI Diet Chart Generator
        </h1>
        <p className="text-xs sm:text-sm text-slate-500">
          Generate balanced Breakfast, Lunch, Evening Snacks, and Dinner suggestions directly from our verified food database.
        </p>
      </div>

      {/* Generator Controls */}
      <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-2xl p-5 shadow-sm space-y-4">
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-3">
          <div className="space-y-1">
            <label className="text-[11px] font-bold uppercase text-slate-500">Diet Type</label>
            <select
              value={dietaryPreference}
              onChange={(e) => setDietaryPreference(e.target.value)}
              className="w-full px-3 py-2.5 rounded-xl bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 text-xs font-bold"
            >
              <option value="all">Balanced (All Foods)</option>
              <option value="vegetarian">Vegetarian</option>
              <option value="vegan">Vegan</option>
              <option value="egg-based">Eggetarian</option>
              <option value="non-vegetarian">Non-Vegetarian</option>
            </select>
          </div>

          <div className="space-y-1">
            <label className="text-[11px] font-bold uppercase text-slate-500">Region Style</label>
            <select
              value={regionStyle}
              onChange={(e) => setRegionStyle(e.target.value)}
              className="w-full px-3 py-2.5 rounded-xl bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 text-xs font-bold"
            >
              <option value="South Indian & Tamil">South Indian &amp; Tamil</option>
              <option value="North Indian">North Indian</option>
              <option value="Global Balanced">Global Balanced</option>
              <option value="Asian">Asian</option>
              <option value="European">European</option>
              <option value="American">American</option>
              <option value="African">African</option>
            </select>
          </div>

          <div className="space-y-1">
            <label className="text-[11px] font-bold uppercase text-slate-500">Budget Tier</label>
            <select
              value={budgetTier}
              onChange={(e) => setBudgetTier(e.target.value)}
              className="w-full px-3 py-2.5 rounded-xl bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 text-xs font-bold"
            >
              <option value="affordable">Affordable Everyday</option>
              <option value="balanced">Balanced Standard</option>
              <option value="flexible">Flexible Global</option>
            </select>
          </div>

          <div className="space-y-1">
            <label className="text-[11px] font-bold uppercase text-slate-500">Calories (min 1400)</label>
            <input
              type="number"
              min="1400"
              max="3800"
              value={targetCalories}
              onChange={(e) => setTargetCalories(e.target.value)}
              className="w-full px-3 py-2.5 rounded-xl bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 text-xs font-bold"
            />
          </div>

          <div className="space-y-1">
            <label className="text-[11px] font-bold uppercase text-slate-500">Protein Target (g)</label>
            <input
              type="number"
              min="45"
              max="200"
              value={targetProtein}
              onChange={(e) => setTargetProtein(e.target.value)}
              className="w-full px-3 py-2.5 rounded-xl bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 text-xs font-bold"
            />
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-3">
          <button
            onClick={handleGenerate}
            disabled={loading}
            className="px-5 py-2.5 rounded-xl bg-brand-500 hover:bg-brand-600 text-white text-xs sm:text-sm font-bold inline-flex items-center gap-2"
          >
            <Sparkles className="w-4 h-4" />
            <span>{loading ? 'Generating...' : chart ? 'Regenerate Diet Chart' : 'Generate Diet Chart'}</span>
          </button>

          {chart && (
            <button
              onClick={handleSaveChart}
              className="px-4 py-2.5 rounded-xl bg-emerald-600 hover:bg-emerald-700 text-white text-xs sm:text-sm font-bold inline-flex items-center gap-2"
            >
              <Save className="w-4 h-4" />
              <span>Save Diet Chart</span>
            </button>
          )}
        </div>

        {notice && (
          <div className="p-3 rounded-xl bg-emerald-50 dark:bg-emerald-950/60 border border-emerald-200 dark:border-emerald-800 text-emerald-700 dark:text-emerald-300 text-xs font-bold flex items-center gap-2">
            <CheckCircle2 className="w-4 h-4" />
            <span>{notice}</span>
          </div>
        )}
      </div>

      {/* Active Generated Chart */}
      {chart && (
        <div className="space-y-4">
          <div className="bg-slate-900 text-white rounded-2xl p-5 flex flex-wrap items-center justify-between gap-4">
            <div>
              <h2 className="text-lg font-extrabold">{chart.title}</h2>
              <p className="text-xs text-slate-300">
                Total: <strong>{chart.total_calories} kcal</strong> &bull; <strong>{chart.total_protein}g protein</strong> &bull;{' '}
                {chart.total_carbs}g carbs &bull; {chart.total_fats}g fat &bull; {chart.total_fiber}g fiber &bull; Est. ₹{chart.total_cost_inr}
              </p>
            </div>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {chart.meals.map((meal) => (
              <div
                key={meal.slot}
                className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-2xl p-5 shadow-sm space-y-3"
              >
                <div className="flex items-center justify-between gap-2">
                  <span className="px-2.5 py-1 rounded-full bg-brand-100 dark:bg-brand-950 text-brand-700 dark:text-brand-300 text-xs font-extrabold">
                    {meal.slot}
                  </span>
                  <button
                    onClick={() => handleReplaceMeal(meal.slot, meal.name)}
                    disabled={replacingSlot === meal.slot}
                    className="px-3 py-1.5 rounded-xl bg-slate-100 dark:bg-slate-800 hover:bg-slate-200 dark:hover:bg-slate-700 text-xs font-bold inline-flex items-center gap-1.5"
                  >
                    <RefreshCw className={`w-3.5 h-3.5 ${replacingSlot === meal.slot ? 'animate-spin' : ''}`} />
                    <span>Replace Meal</span>
                  </button>
                </div>

                <div className="flex items-center gap-3">
                  <img
                    src={meal.image_url || '/food-placeholder.svg'}
                    onError={(e) => {
                      e.currentTarget.src = '/food-placeholder.svg';
                    }}
                    alt={meal.name}
                    className="w-16 h-16 rounded-xl object-cover shrink-0 border border-slate-200 dark:border-slate-700"
                  />
                  <div className="min-w-0">
                    <h3 className="font-extrabold text-sm text-slate-900 dark:text-white">{meal.name}</h3>
                    {meal.tamil_name && (
                      <p className="text-xs font-bold text-emerald-600 dark:text-emerald-400">{meal.tamil_name}</p>
                    )}
                    <p className="text-[11px] text-slate-500">Portion: {meal.portion}</p>
                  </div>
                </div>

                <div className="flex flex-wrap gap-3 text-xs font-bold text-slate-600 dark:text-slate-300">
                  <span className="text-amber-600 dark:text-amber-400">{meal.calories} kcal</span>
                  <span className="text-emerald-600 dark:text-emerald-400">{meal.protein}g Protein</span>
                  <span>{meal.carbs}g Carbs</span>
                  <span>{meal.fiber}g Fiber</span>
                  <span>₹{meal.cost_inr}</span>
                </div>

                {meal.substitutions?.length > 0 && (
                  <div className="p-2.5 rounded-xl bg-slate-50 dark:bg-slate-800/60 text-[11px] text-slate-600 dark:text-slate-400">
                    <strong>Substitutions:</strong> {meal.substitutions.join(' • ')}
                  </div>
                )}
              </div>
            ))}
          </div>

          <div className="p-4 rounded-2xl bg-emerald-50 dark:bg-emerald-950/40 border border-emerald-200 dark:border-emerald-800 text-xs text-slate-700 dark:text-slate-300 space-y-1">
            <p className="font-bold flex items-center gap-1.5 text-emerald-700 dark:text-emerald-300">
              <ShieldCheck className="w-4 h-4" />
              <span>Balanced Nutrition Note</span>
            </p>
            <p>{chart.safety_note}</p>
          </div>
        </div>
      )}

      {/* Saved Diet Charts */}
      <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-2xl p-5 shadow-sm space-y-4">
        <h2 className="font-extrabold text-base text-slate-900 dark:text-white">
          Saved Diet Charts ({savedCharts.length})
        </h2>
        {savedCharts.length === 0 ? (
          <p className="text-xs text-slate-500">No saved diet charts yet. Generate and save a chart above.</p>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
            {savedCharts.map((saved) => (
              <div
                key={saved.id}
                className="p-4 rounded-xl bg-slate-50 dark:bg-slate-800/60 border border-slate-200 dark:border-slate-700 flex items-center justify-between gap-3"
              >
                <div
                  className="min-w-0 cursor-pointer flex-1"
                  onClick={() => {
                    if (saved.chart_data?.meals) setChart(saved.chart_data);
                  }}
                >
                  <p className="text-xs font-extrabold text-slate-900 dark:text-white truncate">{saved.title}</p>
                  <p className="text-[11px] text-slate-500">
                    {saved.chart_data?.total_calories || saved.target_calories} kcal &bull;{' '}
                    {saved.chart_data?.total_protein || saved.target_protein}g protein &bull;{' '}
                    {saved.created_at ? new Date(saved.created_at).toLocaleDateString() : ''}
                  </p>
                </div>
                <button
                  onClick={() => handleDeleteSaved(saved.id)}
                  className="p-2 rounded-lg text-slate-400 hover:text-red-500"
                  aria-label="Delete diet chart"
                >
                  <Trash2 className="w-4 h-4" />
                </button>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
