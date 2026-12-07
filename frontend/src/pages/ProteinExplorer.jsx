import React, { useState, useEffect } from 'react';
import { api } from '../services/api';
import {
  Search,
  Globe2,
  Edit3,
  Check,
  X,
  ChevronRight,
  CheckCircle2,
  Info,
} from 'lucide-react';

const DIETARY_TYPES = ['all', 'vegetarian', 'vegan', 'egg-based', 'non-vegetarian'];
const REGIONS = [
  'All Regions',
  'Tamil Nadu',
  'South India',
  'North India',
  'India',
  'Asia',
  'Europe',
  'America',
  'Africa',
  'Global',
];

export default function ProteinExplorer({ onSelectRecipe }) {
  const [foods, setFoods] = useState([]);
  const [categories, setCategories] = useState(['All Categories']);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState('');
  const [selectedCategory, setSelectedCategory] = useState('All Categories');
  const [selectedRegion, setSelectedRegion] = useState('All Regions');
  const [selectedDiet, setSelectedDiet] = useState('all');
  const [sortBy, setSortBy] = useState('id');
  const [sortOrder, setSortOrder] = useState('asc');

  // Detail Modal for non-recipe foods & nutrition inspection
  const [inspectFood, setInspectFood] = useState(null);

  // Price Edit Modal
  const [editingItem, setEditingItem] = useState(null);
  const [newPrice, setNewPrice] = useState('');
  const [savingPrice, setSavingPrice] = useState(false);

  useEffect(() => {
    api
      .getFoodRegions()
      .then((meta) => {
        if (meta?.categories?.length) {
          setCategories(['All Categories', ...meta.categories]);
        }
      })
      .catch(() => {});
  }, []);

  useEffect(() => {
    fetchFoods();
  }, [selectedCategory, selectedRegion, selectedDiet, sortBy, sortOrder]);

  const fetchFoods = async (customSearch = search) => {
    setLoading(true);
    try {
      const params = { sort_by: sortBy, sort_order: sortOrder };
      if (customSearch.trim()) params.search = customSearch.trim();
      if (selectedCategory !== 'All Categories') params.category = selectedCategory;
      if (selectedRegion !== 'All Regions') params.region = selectedRegion;
      if (selectedDiet !== 'all') params.dietary_type = selectedDiet;

      const data = await api.getFoods(params);
      setFoods(Array.isArray(data) ? data : []);
    } catch (err) {
      console.error('Error fetching foods:', err);
    } finally {
      setLoading(false);
    }
  };

  const handleSearchSubmit = (e) => {
    e.preventDefault();
    fetchFoods(search);
  };

  const handlePriceUpdate = async () => {
    if (!editingItem || !newPrice) return;
    setSavingPrice(true);
    try {
      const updated = await api.adjustFoodPrice(editingItem.id, parseFloat(newPrice));
      setFoods((prev) => prev.map((f) => (f.id === updated.id ? updated : f)));
      setEditingItem(null);
    } catch (err) {
      alert('Failed to update price: ' + err.message);
    } finally {
      setSavingPrice(false);
    }
  };

  return (
    <div className="space-y-6 pb-16 max-w-7xl mx-auto">
      {/* Header */}
      <div className="space-y-1">
        <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-brand-100 dark:bg-brand-950 text-brand-700 dark:text-brand-300 text-xs font-bold">
          <Globe2 className="w-3.5 h-3.5" />
          <span>Global &amp; Tamil Food Nutrition Database</span>
        </div>
        <h1 className="text-2xl sm:text-3xl font-extrabold text-slate-900 dark:text-white">
          Global Food Search &amp; Nutrition Explorer
        </h1>
        <p className="text-xs sm:text-sm text-slate-500">
          Search in English, Tamil (இட்லி, தோசை, சோயா), Tanglish (muttai, kollu, paruppu), or regional names across India, Asia, Europe, America &amp; Africa.
        </p>
      </div>

      {/* Search & Filters */}
      <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-2xl p-4 sm:p-5 shadow-sm space-y-4">
        <form onSubmit={handleSearchSubmit} className="flex flex-col sm:flex-row gap-2">
          <div className="relative flex-1">
            <Search className="w-4 h-4 text-slate-400 absolute left-3.5 top-1/2 -translate-y-1/2" />
            <input
              type="text"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Search e.g. Idli, இட்லி, Dosa, தோசை, Soya Chunks, சோயா, Salmon, Jollof..."
              className="w-full pl-10 pr-4 py-2.5 rounded-xl bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 text-xs sm:text-sm focus:outline-none focus:ring-2 focus:ring-brand-500"
            />
          </div>
          <button
            type="submit"
            className="px-5 py-2.5 rounded-xl bg-brand-500 hover:bg-brand-600 text-white text-xs sm:text-sm font-bold"
          >
            Search Foods
          </button>
          {search && (
            <button
              type="button"
              onClick={() => {
                setSearch('');
                fetchFoods('');
              }}
              className="px-4 py-2.5 rounded-xl border border-slate-200 dark:border-slate-700 text-xs font-bold"
            >
              Clear
            </button>
          )}
        </form>

        {/* Region Filter Pills */}
        <div className="flex items-center gap-1.5 overflow-x-auto pb-1">
          {REGIONS.map((reg) => (
            <button
              key={reg}
              onClick={() => setSelectedRegion(reg)}
              className={`px-3 py-1.5 rounded-xl text-xs font-bold whitespace-nowrap transition-colors ${
                selectedRegion === reg
                  ? 'bg-brand-500 text-white'
                  : 'bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-300 hover:bg-slate-200 dark:hover:bg-slate-700'
              }`}
            >
              {reg}
            </button>
          ))}
        </div>

        {/* Category, Diet & Sort */}
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
          <select
            value={selectedCategory}
            onChange={(e) => setSelectedCategory(e.target.value)}
            className="px-3 py-2 rounded-xl bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 text-xs font-bold"
          >
            {categories.map((c) => (
              <option key={c} value={c}>
                {c}
              </option>
            ))}
          </select>

          <select
            value={selectedDiet}
            onChange={(e) => setSelectedDiet(e.target.value)}
            className="px-3 py-2 rounded-xl bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 text-xs font-bold capitalize"
          >
            {DIETARY_TYPES.map((d) => (
              <option key={d} value={d}>
                Diet: {d}
              </option>
            ))}
          </select>

          <div className="flex gap-2">
            <select
              value={sortBy}
              onChange={(e) => setSortBy(e.target.value)}
              className="flex-1 px-3 py-2 rounded-xl bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 text-xs font-bold"
            >
              <option value="id">Default Order</option>
              <option value="protein">Protein</option>
              <option value="calories">Calories</option>
              <option value="fiber">Fiber</option>
              <option value="cost_per_10g_protein_inr">Protein Value (₹/10g)</option>
              <option value="name">Name (A-Z)</option>
            </select>
            <button
              type="button"
              onClick={() => setSortOrder((prev) => (prev === 'asc' ? 'desc' : 'asc'))}
              className="px-3 py-2 rounded-xl bg-slate-100 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 text-xs font-bold"
            >
              {sortOrder === 'asc' ? 'ASC' : 'DESC'}
            </button>
          </div>
        </div>
      </div>

      {/* Results Count */}
      <div className="text-xs font-bold text-slate-500">
        Showing {foods.length} {foods.length === 1 ? 'food record' : 'food records'}
      </div>

      {/* Food Cards Grid */}
      {loading ? (
        <div className="py-16 text-center text-xs text-slate-400">Loading global food nutrition database...</div>
      ) : foods.length === 0 ? (
        <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-2xl p-10 text-center space-y-2">
          <p className="text-sm font-bold">No matching foods found</p>
          <p className="text-xs text-slate-500">Try searching another English, Tamil, or Tanglish spelling or clear your region filter.</p>
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
          {foods.map((food) => (
            <div
              key={food.id}
              className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-2xl overflow-hidden shadow-sm flex flex-col justify-between"
            >
              <div>
                <div className="relative h-40 bg-slate-900">
                  <img
                    src={food.image_url || '/food-placeholder.svg'}
                    onError={(e) => {
                      e.currentTarget.src = '/food-placeholder.svg';
                    }}
                    alt={food.name}
                    loading="lazy"
                    className="w-full h-full object-cover"
                  />
                  <div className="absolute top-2.5 left-2.5 flex flex-wrap gap-1.5">
                    <span className="px-2 py-0.5 rounded-full bg-black/70 text-white text-[10px] font-bold">
                      {food.region_origin || food.cuisine}
                    </span>
                    <span className="px-2 py-0.5 rounded-full bg-emerald-600/90 text-white text-[10px] font-bold capitalize">
                      {food.dietary_type}
                    </span>
                  </div>
                  <span
                    className={`absolute top-2.5 right-2.5 px-2 py-0.5 rounded-full text-[10px] font-bold ${
                      food.is_verified ? 'bg-emerald-100 text-emerald-800' : 'bg-amber-100 text-amber-800'
                    }`}
                  >
                    {food.is_verified ? 'Verified' : 'Estimated'}
                  </span>
                </div>

                <div className="p-4 space-y-3">
                  <div>
                    <span className="text-[10px] font-bold uppercase tracking-wider text-brand-600 dark:text-brand-400">
                      {food.category}
                    </span>
                    <h3 className="font-extrabold text-sm text-slate-900 dark:text-white leading-snug">
                      {food.name}
                    </h3>
                    {food.tamil_name && (
                      <p className="text-xs font-bold text-emerald-600 dark:text-emerald-400">{food.tamil_name}</p>
                    )}
                    <p className="text-[11px] text-slate-500 mt-0.5">Serving: {food.serving_size}</p>
                  </div>

                  {/* Macro Grid */}
                  <div className="grid grid-cols-4 gap-1.5 text-center bg-slate-50 dark:bg-slate-800/70 p-2.5 rounded-xl border border-slate-200/70 dark:border-slate-700/60">
                    <div>
                      <p className="text-[10px] text-slate-400 font-bold">KCAL</p>
                      <p className="text-xs font-extrabold text-amber-600 dark:text-amber-400">{food.calories}</p>
                    </div>
                    <div>
                      <p className="text-[10px] text-slate-400 font-bold">PROTEIN</p>
                      <p className="text-xs font-extrabold text-emerald-600 dark:text-emerald-400">{food.protein}g</p>
                    </div>
                    <div>
                      <p className="text-[10px] text-slate-400 font-bold">CARBS</p>
                      <p className="text-xs font-extrabold text-slate-800 dark:text-slate-200">{food.carbs}g</p>
                    </div>
                    <div>
                      <p className="text-[10px] text-slate-400 font-bold">FIBER</p>
                      <p className="text-xs font-extrabold text-sky-600 dark:text-sky-400">{food.fiber}g</p>
                    </div>
                  </div>

                  <div className="flex items-center justify-between text-[11px] text-slate-500">
                    <span>
                      Fat: <strong>{food.fats}g</strong> (Sat: {food.saturated_fat}g)
                    </span>
                    <button
                      onClick={() => {
                        setEditingItem(food);
                        setNewPrice(String(food.cost_per_serving_inr));
                      }}
                      className="inline-flex items-center gap-1 font-bold text-slate-700 dark:text-slate-300 hover:text-brand-500"
                    >
                      <span>₹{food.cost_per_serving_inr}</span>
                      <Edit3 className="w-3 h-3" />
                    </button>
                  </div>

                  <p className="text-[10px] text-slate-400 truncate" title={food.nutrition_source}>
                    Source: {food.nutrition_source}
                  </p>
                </div>
              </div>

              <div className="px-4 pb-4 flex gap-2">
                <button
                  onClick={() => setInspectFood(food)}
                  className="flex-1 py-2 rounded-xl border border-slate-200 dark:border-slate-700 text-xs font-bold hover:bg-slate-50 dark:hover:bg-slate-800 inline-flex items-center justify-center gap-1"
                >
                  <Info className="w-3.5 h-3.5" />
                  <span>Full Nutrition</span>
                </button>
                {food.is_recipe && onSelectRecipe && (
                  <button
                    onClick={() => onSelectRecipe(food.id)}
                    className="flex-1 py-2 rounded-xl bg-brand-500 hover:bg-brand-600 text-white text-xs font-bold inline-flex items-center justify-center gap-1"
                  >
                    <span>Recipe</span>
                    <ChevronRight className="w-3.5 h-3.5" />
                  </button>
                )}
              </div>
            </div>
          ))}
        </div>
      )}

      {/* Full Nutrition Inspection Modal */}
      {inspectFood && (
        <div className="fixed inset-0 z-50 bg-slate-950/70 backdrop-blur-sm flex items-center justify-center p-4">
          <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-2xl max-w-lg w-full p-6 space-y-4 max-h-[90vh] overflow-y-auto">
            <div className="flex justify-between items-start gap-3">
              <div>
                <h3 className="text-lg font-extrabold text-slate-900 dark:text-white">{inspectFood.name}</h3>
                {inspectFood.tamil_name && (
                  <p className="text-xs font-bold text-emerald-600 dark:text-emerald-400">{inspectFood.tamil_name}</p>
                )}
                <p className="text-xs text-slate-500">
                  {inspectFood.serving_size} &bull; {inspectFood.region_origin}
                </p>
              </div>
              <button onClick={() => setInspectFood(null)} className="p-1.5 rounded-lg hover:bg-slate-100 dark:hover:bg-slate-800">
                <X className="w-4 h-4" />
              </button>
            </div>

            <div className="grid grid-cols-2 sm:grid-cols-3 gap-2 text-xs">
              {[
                ['Calories', `${inspectFood.calories} kcal`],
                ['Protein', `${inspectFood.protein} g`],
                ['Carbohydrates', `${inspectFood.carbs} g`],
                ['Dietary Fiber', `${inspectFood.fiber} g`],
                ['Total Sugar', `${inspectFood.sugar} g`],
                ['Total Fat', `${inspectFood.fats} g`],
                ['Saturated Fat', `${inspectFood.saturated_fat} g`],
                ['Trans Fat', `${inspectFood.trans_fat ?? 0} g`],
                ['MUFA', `${inspectFood.mufa} g`],
                ['PUFA', `${inspectFood.pufa} g`],
                ['Cholesterol', `${inspectFood.cholesterol_mg ?? 0} mg`],
                ['Sodium', `${inspectFood.sodium_mg} mg`],
                ['Potassium', `${inspectFood.potassium_mg ?? 0} mg`],
                ['Calcium', `${inspectFood.calcium_mg} mg`],
                ['Iron', `${inspectFood.iron_mg} mg`],
                ['Magnesium', `${inspectFood.magnesium_mg ?? 0} mg`],
                ['Zinc', inspectFood.zinc_mg != null ? `${inspectFood.zinc_mg} mg` : 'Data unavailable'],
                ['Vitamin A', `${inspectFood.vitamin_a_mcg ?? 0} mcg`],
                ['Vitamin B', inspectFood.vitamin_b_mg != null ? `${inspectFood.vitamin_b_mg} mg` : 'Data unavailable'],
                ['Vitamin B12', `${inspectFood.vitamin_b12_mcg ?? 0} mcg`],
                ['Vitamin C', `${inspectFood.vitamin_c_mg ?? 0} mg`],
                ['Vitamin D', `${inspectFood.vitamin_d_iu ?? 0} IU`],
                ['Vitamin E', inspectFood.vitamin_e_mg != null ? `${inspectFood.vitamin_e_mg} mg` : 'Data unavailable'],
                ['Vitamin K', inspectFood.vitamin_k_mcg != null ? `${inspectFood.vitamin_k_mcg} mcg` : 'Data unavailable'],
                ['Water Content', inspectFood.water_g != null ? `${inspectFood.water_g} g` : 'Data unavailable'],
              ].map(([label, val]) => (
                <div key={label} className="p-2.5 rounded-xl bg-slate-50 dark:bg-slate-800">
                  <span className="text-[10px] text-slate-400 uppercase block font-bold">{label}</span>
                  <strong className={val === 'Data unavailable' ? 'text-slate-400 italic font-medium' : ''}>{val}</strong>
                </div>
              ))}
            </div>

            <div className="p-3 rounded-xl bg-emerald-50 dark:bg-emerald-950/50 border border-emerald-200 dark:border-emerald-800 text-xs space-y-1">
              <p className="font-bold inline-flex items-center gap-1.5 text-emerald-700 dark:text-emerald-300">
                <CheckCircle2 className="w-3.5 h-3.5" />
                <span>Data Source: {inspectFood.nutrition_source} ({inspectFood.is_verified ? 'Verified' : 'Recipe Estimate'})</span>
              </p>
              {inspectFood.missing_nutrients_note && (
                <p className="text-slate-600 dark:text-slate-400">{inspectFood.missing_nutrients_note}</p>
              )}
            </div>
          </div>
        </div>
      )}

      {/* Price Edit Modal */}
      {editingItem && (
        <div className="fixed inset-0 z-50 bg-slate-950/70 backdrop-blur-sm flex items-center justify-center p-4">
          <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-2xl max-w-sm w-full p-5 space-y-4">
            <h3 className="font-extrabold text-sm">Update Local Price (₹)</h3>
            <p className="text-xs text-slate-500">{editingItem.name}</p>
            <input
              type="number"
              step="0.5"
              value={newPrice}
              onChange={(e) => setNewPrice(e.target.value)}
              className="w-full px-3.5 py-2.5 rounded-xl bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 text-sm font-bold"
            />
            <div className="flex justify-end gap-2">
              <button onClick={() => setEditingItem(null)} className="px-4 py-2 rounded-xl text-xs font-bold">
                Cancel
              </button>
              <button
                onClick={handlePriceUpdate}
                disabled={savingPrice}
                className="px-4 py-2 rounded-xl bg-brand-500 text-white text-xs font-bold inline-flex items-center gap-1"
              >
                <Check className="w-3.5 h-3.5" />
                <span>{savingPrice ? 'Saving...' : 'Save'}</span>
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
