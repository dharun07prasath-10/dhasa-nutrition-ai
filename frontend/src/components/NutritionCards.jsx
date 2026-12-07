import React, { useState } from 'react';
import {
  Flame,
  Dumbbell,
  Wheat,
  Droplets,
  Heart,
  AlertCircle,
  ChevronDown,
  ChevronUp,
} from 'lucide-react';

function fmt(val, unit = '', decimals = 1) {
  if (val === null || val === undefined || Number.isNaN(Number(val))) {
    return 'Data unavailable';
  }
  const num = Number(val);
  const rounded = decimals === 0 ? Math.round(num) : Number(num.toFixed(decimals));
  return `${rounded}${unit ? ` ${unit}` : ''}`;
}

export default function NutritionCards({ data }) {
  const [viewMode, setViewMode] = useState('serving'); // 'serving' | '100g'
  const [showMicros, setShowMicros] = useState(true);

  if (!data) return null;

  const p100 = data.per_100g || {};
  const is100g = viewMode === '100g' && Object.keys(p100).length > 0;

  const val = (servingKey, p100Key = servingKey) =>
    is100g ? p100[p100Key] : data[servingKey];

  const mufaVal = val(is100g ? 'mufa' : 'good_fats_mufa', 'mufa') ?? data.mufa ?? 0;
  const pufaVal = val(is100g ? 'pufa' : 'good_fats_pufa', 'pufa') ?? data.pufa ?? 0;

  return (
    <div className="space-y-6">
      {/* Per Serving vs Per 100g Toggle */}
      <div className="flex flex-wrap items-center justify-between gap-3 bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-2xl px-4 py-3">
        <div className="text-xs font-bold text-slate-600 dark:text-slate-300">
          Nutrition View:{' '}
          <span className="text-brand-600 dark:text-brand-400">
            {is100g ? 'Per 100 grams' : `Per Selected Serving (${data.serving_size || `${data.serving_weight_g || 100}g`})`}
          </span>
        </div>
        <div className="inline-flex rounded-xl bg-slate-100 dark:bg-slate-800 p-1">
          <button
            type="button"
            onClick={() => setViewMode('serving')}
            className={`px-3 py-1.5 rounded-lg text-xs font-bold transition-colors ${
              !is100g ? 'bg-brand-500 text-white' : 'text-slate-600 dark:text-slate-300'
            }`}
          >
            Selected Serving
          </button>
          <button
            type="button"
            onClick={() => setViewMode('100g')}
            className={`px-3 py-1.5 rounded-lg text-xs font-bold transition-colors ${
              is100g ? 'bg-brand-500 text-white' : 'text-slate-600 dark:text-slate-300'
            }`}
          >
            Per 100g
          </button>
        </div>
      </div>

      {/* 4 Core Macro Cards */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-3 md:gap-4">
        <div className="bg-gradient-to-br from-amber-500/10 to-orange-500/10 border border-amber-200 dark:border-amber-800/60 rounded-2xl p-4 flex flex-col justify-between">
          <div className="flex items-center justify-between">
            <span className="text-xs font-bold uppercase tracking-wider text-amber-700 dark:text-amber-400">Calories</span>
            <div className="p-2 rounded-xl bg-amber-500 text-white">
              <Flame className="w-4 h-4" />
            </div>
          </div>
          <div className="mt-3">
            <div className="text-2xl md:text-3xl font-extrabold text-slate-900 dark:text-white">
              {fmt(val('calories'), 'kcal', 0)}
            </div>
            <p className="text-xs text-slate-500 dark:text-slate-400 mt-1">
              {is100g ? 'Per 100g reference' : `${data.calories_per_100g || 0} kcal / 100g`}
            </p>
          </div>
        </div>

        <div className="bg-gradient-to-br from-emerald-500/10 to-teal-500/10 border border-emerald-200 dark:border-emerald-800/60 rounded-2xl p-4 flex flex-col justify-between">
          <div className="flex items-center justify-between">
            <span className="text-xs font-bold uppercase tracking-wider text-emerald-700 dark:text-emerald-400">Protein</span>
            <div className="p-2 rounded-xl bg-emerald-600 text-white">
              <Dumbbell className="w-4 h-4" />
            </div>
          </div>
          <div className="mt-3">
            <div className="text-2xl md:text-3xl font-extrabold text-emerald-600 dark:text-emerald-400">
              {fmt(val('protein'), 'g', 1)}
            </div>
            <p className="text-xs text-slate-500 dark:text-slate-400 mt-1">Muscle &amp; tissue repair</p>
          </div>
        </div>

        <div className="bg-gradient-to-br from-sky-500/10 to-blue-500/10 border border-sky-200 dark:border-sky-800/60 rounded-2xl p-4 flex flex-col justify-between">
          <div className="flex items-center justify-between">
            <span className="text-xs font-bold uppercase tracking-wider text-sky-700 dark:text-sky-400">Carbs &amp; Fiber</span>
            <div className="p-2 rounded-xl bg-sky-600 text-white">
              <Wheat className="w-4 h-4" />
            </div>
          </div>
          <div className="mt-3">
            <div className="text-2xl md:text-3xl font-extrabold text-slate-900 dark:text-white">
              {fmt(val('carbs'), 'g', 1)}
            </div>
            <p className="text-xs text-slate-500 dark:text-slate-400 mt-1 flex items-center justify-between gap-1">
              <span>Fiber: <strong className="text-sky-600 dark:text-sky-400">{fmt(val('fiber'), 'g', 1)}</strong></span>
              <span>Sugar: {fmt(val('sugar'), 'g', 1)}</span>
            </p>
          </div>
        </div>

        <div className="bg-gradient-to-br from-purple-500/10 to-pink-500/10 border border-purple-200 dark:border-purple-800/60 rounded-2xl p-4 flex flex-col justify-between">
          <div className="flex items-center justify-between">
            <span className="text-xs font-bold uppercase tracking-wider text-purple-700 dark:text-purple-400">Total Fat</span>
            <div className="p-2 rounded-xl bg-purple-600 text-white">
              <Droplets className="w-4 h-4" />
            </div>
          </div>
          <div className="mt-3">
            <div className="text-2xl md:text-3xl font-extrabold text-slate-900 dark:text-white">
              {fmt(val('fats'), 'g', 1)}
            </div>
            <p className="text-xs text-slate-500 dark:text-slate-400 mt-1">
              Sat Fat: {fmt(val('saturated_fat'), 'g', 1)}
            </p>
          </div>
        </div>
      </div>

      {/* Fat Composition Breakdown */}
      <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-2xl p-5 shadow-sm space-y-4">
        <div className="flex items-center justify-between border-b border-slate-100 dark:border-slate-800 pb-3">
          <div className="flex items-center gap-2">
            <Heart className="w-5 h-5 text-rose-500" />
            <h3 className="font-bold text-slate-900 dark:text-white text-base">Fat Composition Analysis</h3>
          </div>
          <span className="text-xs text-slate-500">{is100g ? 'Per 100g' : 'Per Serving'}</span>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          <div className="bg-emerald-50/60 dark:bg-emerald-950/20 border border-emerald-200 dark:border-emerald-800/40 rounded-xl p-4 space-y-2">
            <div className="flex items-center justify-between">
              <span className="text-xs font-bold uppercase tracking-wider text-emerald-700 dark:text-emerald-400">
                Unsaturated Fats
              </span>
              <span className="px-2 py-0.5 text-[10px] font-bold rounded bg-emerald-600 text-white">MUFA + PUFA</span>
            </div>
            <div className="text-xl font-bold text-slate-900 dark:text-white">
              {((Number(mufaVal) || 0) + (Number(pufaVal) || 0)).toFixed(2)} g
            </div>
            <ul className="text-xs text-slate-600 dark:text-slate-400 space-y-1 pt-1">
              <li className="flex justify-between">
                <span>Monounsaturated (MUFA):</span>
                <strong>{fmt(mufaVal, 'g', 2)}</strong>
              </li>
              <li className="flex justify-between">
                <span>Polyunsaturated (PUFA):</span>
                <strong>{fmt(pufaVal, 'g', 2)}</strong>
              </li>
            </ul>
          </div>

          <div className="bg-amber-50/60 dark:bg-amber-950/20 border border-amber-200 dark:border-amber-800/40 rounded-xl p-4 space-y-2">
            <div className="flex items-center justify-between">
              <span className="text-xs font-bold uppercase tracking-wider text-amber-700 dark:text-amber-400">
                Saturated Fat
              </span>
              <span className="px-2 py-0.5 text-[10px] font-bold rounded bg-amber-500 text-white">MODERATION</span>
            </div>
            <div className="text-xl font-bold text-slate-900 dark:text-white">
              {fmt(val('saturated_fat'), 'g', 2)}
            </div>
            <p className="text-xs text-slate-600 dark:text-slate-400 leading-relaxed">
              Keep saturated fat balanced within daily calorie guidelines.
            </p>
          </div>

          <div className="bg-rose-50/60 dark:bg-rose-950/20 border border-rose-200 dark:border-rose-800/40 rounded-xl p-4 space-y-2">
            <div className="flex items-center justify-between">
              <span className="text-xs font-bold uppercase tracking-wider text-rose-700 dark:text-rose-400">
                Trans Fat
              </span>
              <span className="px-2 py-0.5 text-[10px] font-bold rounded bg-rose-600 text-white">MINIMIZE</span>
            </div>
            <div className="text-xl font-bold text-slate-900 dark:text-white">
              {fmt(val('trans_fat'), 'g', 2)}
            </div>
            <p className="text-xs text-slate-600 dark:text-slate-400 leading-relaxed">
              Industrial trans fats elevate cardiovascular risk; whole foods have zero or trace amounts.
            </p>
          </div>
        </div>
      </div>

      {/* Complete Minerals, Vitamins & Water Content (All 24 Nutrients) */}
      <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-2xl p-5 shadow-sm">
        <button
          type="button"
          onClick={() => setShowMicros(!showMicros)}
          className="w-full flex items-center justify-between text-left font-bold text-slate-900 dark:text-white"
        >
          <div className="flex items-center gap-2">
            <AlertCircle className="w-5 h-5 text-brand-600 dark:text-brand-400" />
            <span>Complete Micronutrients, Vitamins &amp; Water Content</span>
          </div>
          <div className="flex items-center gap-1 text-xs sm:text-sm text-brand-600 dark:text-brand-400 font-semibold">
            <span>{showMicros ? 'Hide Details' : 'Show All 24 Nutrients'}</span>
            {showMicros ? <ChevronUp className="w-4 h-4" /> : <ChevronDown className="w-4 h-4" />}
          </div>
        </button>

        {showMicros && (
          <div className="mt-4 pt-4 border-t border-slate-100 dark:border-slate-800 grid grid-cols-2 sm:grid-cols-3 md:grid-cols-5 gap-3">
            {[
              { label: 'Cholesterol', value: fmt(val('cholesterol_mg'), 'mg', 1) },
              { label: 'Sodium', value: fmt(val('sodium_mg'), 'mg', 0) },
              { label: 'Potassium', value: fmt(val('potassium_mg'), 'mg', 0) },
              { label: 'Calcium', value: fmt(val('calcium_mg'), 'mg', 0) },
              { label: 'Iron', value: fmt(val('iron_mg'), 'mg', 1) },
              { label: 'Magnesium', value: fmt(val('magnesium_mg'), 'mg', 0) },
              { label: 'Zinc', value: fmt(val('zinc_mg'), 'mg', 2) },
              { label: 'Vitamin A', value: fmt(val('vitamin_a_mcg'), 'mcg', 0) },
              { label: 'Vitamin B', value: fmt(val('vitamin_b_mg'), 'mg', 2) },
              { label: 'Vitamin B12', value: fmt(val('vitamin_b12_mcg'), 'mcg', 1) },
              { label: 'Vitamin C', value: fmt(val('vitamin_c_mg'), 'mg', 1) },
              { label: 'Vitamin D', value: fmt(val('vitamin_d_iu'), 'IU', 0) },
              { label: 'Vitamin E', value: fmt(val('vitamin_e_mg'), 'mg', 2) },
              { label: 'Vitamin K', value: fmt(val('vitamin_k_mcg'), 'mcg', 1) },
              { label: 'Water Content', value: fmt(val('water_g'), 'g', 1) },
            ].map((item) => (
              <div key={item.label} className="p-3 rounded-xl bg-slate-50 dark:bg-slate-800/60">
                <span className="text-[11px] text-slate-500 uppercase font-semibold">{item.label}</span>
                <p
                  className={`text-sm font-bold mt-0.5 ${
                    item.value === 'Data unavailable'
                      ? 'text-slate-400 italic text-xs'
                      : 'text-slate-800 dark:text-slate-200'
                  }`}
                >
                  {item.value}
                </p>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
