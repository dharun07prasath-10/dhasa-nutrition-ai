import React, { useState, useEffect } from 'react';
import { api } from '../services/api';
import {
  ResponsiveContainer,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  PieChart,
  Pie,
  Cell,
} from 'recharts';
import {
  ShieldCheck,
  Users,
  Utensils,
  BarChart3,
  LayoutDashboard,
  Search,
  Plus,
  Edit3,
  Trash2,
  X,
  CheckCircle2,
  AlertCircle,
  Upload,
  Activity,
} from 'lucide-react';

const ALL_24_CATEGORIES = [
  'Fruits',
  'Vegetables',
  'Nuts and seeds',
  'Dry fruits',
  'Cereals and grains',
  'Rice varieties',
  'Pulses and lentils',
  'Meat and poultry',
  'Fish and seafood',
  'Eggs',
  'Milk and dairy products',
  'Bakery products',
  'Snacks',
  'Fast foods',
  'Traditional Indian foods',
  'Chinese foods',
  'Japanese foods',
  'Korean foods',
  'Italian foods',
  'Mexican foods',
  'Beverages',
  'Homemade foods',
  'Packaged foods',
  'Other international cuisines',
];

const CHART_COLORS = ['#10b981', '#0ea5e9', '#f59e0b', '#8b5cf6', '#ec4899', '#14b8a6'];

const EMPTY_FOOD_FORM = {
  name: '',
  tamil_name: '',
  regional_names_text: '',
  region_origin: 'India',
  category: 'Traditional Indian foods',
  serving_size: '100g (cooked)',
  serving_weight_g: 100,
  weight_status: 'cooked',
  dietary_type: 'vegetarian',
  calories: 150,
  protein: 8,
  carbs: 20,
  fats: 4,
  fiber: 3,
  sugar: 1,
  saturated_fat: 1,
  trans_fat: 0,
  mufa: 1.5,
  pufa: 1,
  cholesterol_mg: 0,
  sodium_mg: 120,
  potassium_mg: 200,
  calcium_mg: 30,
  iron_mg: 1.2,
  magnesium_mg: 25,
  zinc_mg: '',
  vitamin_a_mcg: 0,
  vitamin_b_mg: '',
  vitamin_b12_mcg: 0,
  vitamin_c_mg: 0,
  vitamin_d_iu: 0,
  vitamin_e_mg: '',
  vitamin_k_mcg: '',
  water_g: '',
  cost_per_serving_inr: 20,
  cuisine: 'Indian',
  nutrition_source: 'USDA FoodData Central',
  is_verified: true,
  image_url: '',
};

export default function AdminDashboard() {
  const [section, setSection] = useState('overview'); // overview | users | foods | analytics
  const [stats, setStats] = useState(null);
  const [analytics, setAnalytics] = useState(null);
  const [users, setUsers] = useState([]);
  const [userSearch, setUserSearch] = useState('');
  const [userStatusFilter, setUserStatusFilter] = useState('all');
  const [userRoleFilter, setUserRoleFilter] = useState('all');
  const [foods, setFoods] = useState([]);
  const [foodSearch, setFoodSearch] = useState('');
  const [selectedActivity, setSelectedActivity] = useState(null);

  const [foodModalOpen, setFoodModalOpen] = useState(false);
  const [editingFoodId, setEditingFoodId] = useState(null);
  const [foodForm, setFoodForm] = useState(EMPTY_FOOD_FORM);
  const [uploadingImg, setUploadingImg] = useState(false);
  const [notice, setNotice] = useState('');
  const [error, setError] = useState('');

  const loadAll = async () => {
    try {
      const [s, a, u, f] = await Promise.all([
        api.getAdminStats(),
        api.getAdminAnalytics(),
        api.getAdminUsers({ search: userSearch, status: userStatusFilter, role: userRoleFilter }),
        api.getFoods(foodSearch ? { search: foodSearch } : {}),
      ]);
      setStats(s);
      setAnalytics(a);
      setUsers(u);
      setFoods(f);
    } catch (err) {
      setError(err.message);
    }
  };

  useEffect(() => {
    loadAll();
  }, []);

  const searchUsers = async (e) => {
    if (e) e.preventDefault();
    try {
      setUsers(await api.getAdminUsers({ search: userSearch, status: userStatusFilter, role: userRoleFilter }));
    } catch (err) {
      setError(err.message);
    }
  };

  const searchFoods = async (e) => {
    e.preventDefault();
    try {
      setFoods(await api.getFoods(foodSearch ? { search: foodSearch } : {}));
    } catch (err) {
      setError(err.message);
    }
  };

  const handleOpenUserActivity = async (userId) => {
    try {
      const data = await api.getAdminUserActivity(userId);
      setSelectedActivity(data);
    } catch (err) {
      setError(err.message);
    }
  };

  const handleToggleUserStatus = async (u) => {
    const nextStatus = u.account_status === 'active' ? 'suspended' : 'active';
    try {
      const updated = await api.updateAdminUser(u.id, { account_status: nextStatus });
      setUsers((prev) => prev.map((x) => (x.id === updated.id ? updated : x)));
      setNotice(`Updated ${updated.full_name} status to ${updated.account_status}.`);
      setStats(await api.getAdminStats());
    } catch (err) {
      setError(err.message);
    }
  };

  const openAddFood = () => {
    setEditingFoodId(null);
    setFoodForm(EMPTY_FOOD_FORM);
    setFoodModalOpen(true);
  };

  const openEditFood = (food) => {
    setEditingFoodId(food.id);
    let regText = '';
    try {
      const arr = JSON.parse(food.regional_names || '[]');
      regText = Array.isArray(arr) ? arr.join(', ') : '';
    } catch {
      regText = '';
    }
    setFoodForm({
      name: food.name,
      tamil_name: food.tamil_name || '',
      regional_names_text: regText,
      region_origin: food.region_origin || 'India',
      category: food.category || 'Traditional Indian foods',
      serving_size: food.serving_size || '100g',
      serving_weight_g: food.serving_weight_g || 100,
      weight_status: food.weight_status || 'cooked',
      dietary_type: food.dietary_type || 'vegetarian',
      calories: food.calories,
      protein: food.protein,
      carbs: food.carbs,
      fats: food.fats,
      fiber: food.fiber,
      sugar: food.sugar,
      saturated_fat: food.saturated_fat,
      trans_fat: food.trans_fat || 0,
      mufa: food.mufa,
      pufa: food.pufa,
      cholesterol_mg: food.cholesterol_mg || 0,
      sodium_mg: food.sodium_mg,
      potassium_mg: food.potassium_mg || 0,
      calcium_mg: food.calcium_mg || 0,
      iron_mg: food.iron_mg || 0,
      magnesium_mg: food.magnesium_mg || 0,
      zinc_mg: food.zinc_mg ?? '',
      vitamin_a_mcg: food.vitamin_a_mcg || 0,
      vitamin_b_mg: food.vitamin_b_mg ?? '',
      vitamin_b12_mcg: food.vitamin_b12_mcg || 0,
      vitamin_c_mg: food.vitamin_c_mg || 0,
      vitamin_d_iu: food.vitamin_d_iu || 0,
      vitamin_e_mg: food.vitamin_e_mg ?? '',
      vitamin_k_mcg: food.vitamin_k_mcg ?? '',
      water_g: food.water_g ?? '',
      cost_per_serving_inr: food.cost_per_serving_inr,
      cuisine: food.cuisine || 'Global',
      nutrition_source: food.nutrition_source || 'USDA FoodData Central',
      is_verified: Boolean(food.is_verified),
      image_url: food.image_url || '',
    });
    setFoodModalOpen(true);
  };

  const handleImageUpload = async (e) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setUploadingImg(true);
    try {
      const res = await api.adminUploadImage(file);
      setFoodForm((prev) => ({ ...prev, image_url: res.image_url }));
    } catch (err) {
      setError('Image upload failed: ' + err.message);
    } finally {
      setUploadingImg(false);
    }
  };

  const handleSaveFood = async (e) => {
    e.preventDefault();
    setError('');
    try {
      const optNum = (v) => (v === '' || v === null || v === undefined ? null : Number(v));
      const payload = {
        name: foodForm.name,
        tamil_name: foodForm.tamil_name,
        regional_names: foodForm.regional_names_text
          .split(',')
          .map((s) => s.trim())
          .filter(Boolean),
        region_origin: foodForm.region_origin,
        category: foodForm.category,
        serving_size: foodForm.serving_size,
        serving_weight_g: Number(foodForm.serving_weight_g),
        weight_status: foodForm.weight_status,
        dietary_type: foodForm.dietary_type,
        calories: Number(foodForm.calories),
        protein: Number(foodForm.protein),
        carbs: Number(foodForm.carbs),
        fats: Number(foodForm.fats),
        fiber: Number(foodForm.fiber),
        sugar: Number(foodForm.sugar),
        saturated_fat: Number(foodForm.saturated_fat),
        trans_fat: Number(foodForm.trans_fat),
        mufa: Number(foodForm.mufa),
        pufa: Number(foodForm.pufa),
        cholesterol_mg: Number(foodForm.cholesterol_mg),
        sodium_mg: Number(foodForm.sodium_mg),
        potassium_mg: Number(foodForm.potassium_mg),
        calcium_mg: Number(foodForm.calcium_mg),
        iron_mg: Number(foodForm.iron_mg),
        magnesium_mg: Number(foodForm.magnesium_mg),
        zinc_mg: optNum(foodForm.zinc_mg),
        vitamin_a_mcg: Number(foodForm.vitamin_a_mcg),
        vitamin_b_mg: optNum(foodForm.vitamin_b_mg),
        vitamin_b12_mcg: Number(foodForm.vitamin_b12_mcg),
        vitamin_c_mg: Number(foodForm.vitamin_c_mg),
        vitamin_d_iu: Number(foodForm.vitamin_d_iu),
        vitamin_e_mg: optNum(foodForm.vitamin_e_mg),
        vitamin_k_mcg: optNum(foodForm.vitamin_k_mcg),
        water_g: optNum(foodForm.water_g),
        cost_per_serving_inr: Number(foodForm.cost_per_serving_inr),
        cuisine: foodForm.cuisine,
        nutrition_source: foodForm.nutrition_source,
        is_verified: Boolean(foodForm.is_verified),
        image_url: foodForm.image_url,
      };
      if (editingFoodId) {
        const updated = await api.adminUpdateFood(editingFoodId, payload);
        setFoods((prev) => prev.map((f) => (f.id === updated.id ? updated : f)));
        setNotice(`Updated '${updated.name}'.`);
      } else {
        const created = await api.adminCreateFood(payload);
        setFoods((prev) => [created, ...prev]);
        setNotice(`Added '${created.name}' to food database.`);
      }
      setFoodModalOpen(false);
      setStats(await api.getAdminStats());
    } catch (err) {
      setError(err.message);
    }
  };

  const handleDeleteFood = async (food) => {
    if (!window.confirm(`Delete '${food.name}' from the database?`)) return;
    try {
      await api.adminDeleteFood(food.id);
      setFoods((prev) => prev.filter((f) => f.id !== food.id));
      setNotice(`Deleted '${food.name}'.`);
      setStats(await api.getAdminStats());
    } catch (err) {
      setError(err.message);
    }
  };

  return (
    <div className="space-y-6 pb-16 max-w-7xl mx-auto">
      <div className="rounded-3xl bg-gradient-to-r from-emerald-600 via-teal-600 to-sky-600 text-white p-6 shadow-md">
        <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-white/15 text-xs font-bold">
          <ShieldCheck className="w-3.5 h-3.5" />
          <span>Authorized Admin Control Center</span>
        </div>
        <h1 className="text-2xl sm:text-3xl font-extrabold mt-2">DHASA AI Admin Dashboard</h1>
        <p className="text-xs sm:text-sm text-emerald-50 mt-1">
          Real-time database analytics, user account management, global food curation, and scanner telemetry.
        </p>
      </div>

      {notice && (
        <div className="p-3 rounded-xl bg-emerald-50 dark:bg-emerald-950/60 border border-emerald-200 dark:border-emerald-800 text-emerald-700 dark:text-emerald-300 text-xs font-bold flex items-center gap-2">
          <CheckCircle2 className="w-4 h-4" />
          <span>{notice}</span>
        </div>
      )}
      {error && (
        <div className="p-3 rounded-xl bg-red-50 dark:bg-red-950/60 border border-red-200 dark:border-red-800 text-red-700 dark:text-red-300 text-xs font-bold flex items-center gap-2">
          <AlertCircle className="w-4 h-4" />
          <span>{error}</span>
        </div>
      )}

      {/* Navigation Tabs */}
      <div className="flex flex-wrap gap-2">
        {[
          { id: 'overview', label: 'Overview', icon: LayoutDashboard },
          { id: 'users', label: `User Management (${users.length})`, icon: Users },
          { id: 'foods', label: `Food Database (${foods.length})`, icon: Utensils },
          { id: 'analytics', label: 'Scanner Analytics', icon: BarChart3 },
        ].map((tab) => {
          const Icon = tab.icon;
          return (
            <button
              key={tab.id}
              onClick={() => setSection(tab.id)}
              className={`px-4 py-2.5 rounded-xl text-xs font-bold inline-flex items-center gap-2 transition-colors ${
                section === tab.id
                  ? 'bg-brand-500 text-white shadow-sm'
                  : 'bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 text-slate-700 dark:text-slate-300'
              }`}
            >
              <Icon className="w-4 h-4" />
              <span>{tab.label}</span>
            </button>
          );
        })}
      </div>

      {/* OVERVIEW SECTION */}
      {section === 'overview' && stats && (
        <div className="space-y-6">
          <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-5 gap-4">
            <div className="bg-gradient-to-br from-emerald-500/10 to-teal-500/10 border border-emerald-200 dark:border-emerald-800 rounded-2xl p-4">
              <p className="text-[11px] font-bold text-emerald-700 dark:text-emerald-400 uppercase">Registered Users</p>
              <p className="text-2xl font-extrabold mt-1">{stats.total_users}</p>
              <p className="text-[11px] text-slate-500">{stats.active_users} active &bull; {stats.suspended_users} suspended</p>
            </div>
            <div className="bg-gradient-to-br from-sky-500/10 to-blue-500/10 border border-sky-200 dark:border-sky-800 rounded-2xl p-4">
              <p className="text-[11px] font-bold text-sky-700 dark:text-sky-400 uppercase">Food Records</p>
              <p className="text-2xl font-extrabold mt-1">{stats.total_foods}</p>
              <p className="text-[11px] text-slate-500">{stats.verified_foods} verified entries</p>
            </div>
            <div className="bg-gradient-to-br from-amber-500/10 to-orange-500/10 border border-amber-200 dark:border-amber-800 rounded-2xl p-4">
              <p className="text-[11px] font-bold text-amber-700 dark:text-amber-400 uppercase">Total / Daily Scans</p>
              <p className="text-2xl font-extrabold mt-1">{stats.total_scans}</p>
              <p className="text-[11px] text-slate-500">{stats.daily_scans} in last 24h</p>
            </div>
            <div className="bg-gradient-to-br from-violet-500/10 to-purple-500/10 border border-violet-200 dark:border-violet-800 rounded-2xl p-4">
              <p className="text-[11px] font-bold text-violet-700 dark:text-violet-400 uppercase">Weekly Scans</p>
              <p className="text-2xl font-extrabold mt-1">{stats.weekly_scans}</p>
              <p className="text-[11px] text-slate-500">Last 7 days</p>
            </div>
            <div className="bg-gradient-to-br from-rose-500/10 to-pink-500/10 border border-rose-200 dark:border-rose-800 rounded-2xl p-4">
              <p className="text-[11px] font-bold text-rose-700 dark:text-rose-400 uppercase">Monthly Scans</p>
              <p className="text-2xl font-extrabold mt-1">{stats.monthly_scans}</p>
              <p className="text-[11px] text-slate-500">Last 30 days</p>
            </div>
          </div>

          {analytics && (
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
              <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-2xl p-5 space-y-3">
                <h3 className="font-extrabold text-sm">Daily Scans (Last 7 Days)</h3>
                <div className="h-60">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={analytics.daily_scan_series}>
                      <XAxis dataKey="date" tick={{ fontSize: 11 }} />
                      <YAxis allowDecimals={false} tick={{ fontSize: 11 }} />
                      <Tooltip />
                      <Bar dataKey="scans" fill="#10b981" radius={[6, 6, 0, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              </div>

              <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-2xl p-5 space-y-3">
                <h3 className="font-extrabold text-sm">Popular Food Categories</h3>
                <div className="h-60">
                  <ResponsiveContainer width="100%" height="100%">
                    <PieChart>
                      <Pie
                        data={analytics.popular_categories}
                        dataKey="count"
                        nameKey="category"
                        cx="50%"
                        cy="50%"
                        outerRadius={80}
                        label={({ category }) => category.slice(0, 14)}
                      >
                        {analytics.popular_categories.map((_, idx) => (
                          <Cell key={idx} fill={CHART_COLORS[idx % CHART_COLORS.length]} />
                        ))}
                      </Pie>
                      <Tooltip />
                    </PieChart>
                  </ResponsiveContainer>
                </div>
              </div>
            </div>
          )}
        </div>
      )}

      {/* USER MANAGEMENT */}
      {section === 'users' && (
        <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-2xl p-5 space-y-4">
          <form onSubmit={searchUsers} className="flex flex-wrap gap-2">
            <div className="relative flex-1 min-w-[200px]">
              <Search className="w-4 h-4 text-slate-400 absolute left-3.5 top-1/2 -translate-y-1/2" />
              <input
                type="text"
                value={userSearch}
                onChange={(e) => setUserSearch(e.target.value)}
                placeholder="Search users by name or email..."
                className="w-full pl-10 pr-4 py-2 rounded-xl bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 text-xs"
              />
            </div>
            <select
              value={userStatusFilter}
              onChange={(e) => setUserStatusFilter(e.target.value)}
              className="px-3 py-2 rounded-xl bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 text-xs font-bold"
            >
              <option value="all">All Status</option>
              <option value="active">Active</option>
              <option value="suspended">Suspended</option>
            </select>
            <select
              value={userRoleFilter}
              onChange={(e) => setUserRoleFilter(e.target.value)}
              className="px-3 py-2 rounded-xl bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 text-xs font-bold"
            >
              <option value="all">All Roles</option>
              <option value="user">User</option>
              <option value="admin">Admin</option>
            </select>
            <button type="submit" className="px-4 py-2 rounded-xl bg-brand-500 text-white text-xs font-bold">
              Filter
            </button>
          </form>

          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead>
                <tr className="border-b border-slate-200 dark:border-slate-800 text-slate-500 uppercase text-[10px]">
                  <th className="py-2.5 pr-3">ID</th>
                  <th className="py-2.5 pr-3">Name</th>
                  <th className="py-2.5 pr-3">Email</th>
                  <th className="py-2.5 pr-3">Role</th>
                  <th className="py-2.5 pr-3">Scans</th>
                  <th className="py-2.5 pr-3">Registered</th>
                  <th className="py-2.5 pr-3">Last Login</th>
                  <th className="py-2.5 pr-3">Status</th>
                  <th className="py-2.5 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                {users.map((u) => (
                  <tr key={u.id} className="hover:bg-slate-50 dark:hover:bg-slate-800/40">
                    <td className="py-3 pr-3 font-mono">#{u.id}</td>
                    <td className="py-3 pr-3 font-bold">{u.full_name}</td>
                    <td className="py-3 pr-3 text-slate-500">{u.email}</td>
                    <td className="py-3 pr-3 capitalize">{u.role}</td>
                    <td className="py-3 pr-3 font-bold">{u.scan_count}</td>
                    <td className="py-3 pr-3 text-slate-500">
                      {u.created_at ? new Date(u.created_at).toLocaleDateString() : '-'}
                    </td>
                    <td className="py-3 pr-3 text-slate-500">
                      {u.last_login ? new Date(u.last_login).toLocaleString() : 'Never'}
                    </td>
                    <td className="py-3 pr-3">
                      <span
                        className={`px-2 py-0.5 rounded-full text-[10px] font-bold capitalize ${
                          u.account_status === 'active'
                            ? 'bg-emerald-100 text-emerald-700'
                            : 'bg-red-100 text-red-700'
                        }`}
                      >
                        {u.account_status}
                      </span>
                    </td>
                    <td className="py-3 text-right space-x-2 whitespace-nowrap">
                      <button
                        onClick={() => handleOpenUserActivity(u.id)}
                        className="px-2.5 py-1 rounded-lg bg-slate-100 dark:bg-slate-800 font-bold inline-flex items-center gap-1"
                      >
                        <Activity className="w-3 h-3" />
                        <span>Activity</span>
                      </button>
                      <button
                        onClick={() => handleToggleUserStatus(u)}
                        className={`px-2.5 py-1 rounded-lg font-bold ${
                          u.account_status === 'active'
                            ? 'bg-amber-100 text-amber-800'
                            : 'bg-emerald-100 text-emerald-800'
                        }`}
                      >
                        {u.account_status === 'active' ? 'Suspend' : 'Activate'}
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* FOOD DATABASE MANAGEMENT */}
      {section === 'foods' && (
        <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-2xl p-5 space-y-4">
          <div className="flex flex-wrap justify-between gap-3">
            <form onSubmit={searchFoods} className="flex gap-2 flex-1 min-w-[240px]">
              <input
                type="text"
                value={foodSearch}
                onChange={(e) => setFoodSearch(e.target.value)}
                placeholder="Search foods by name, Tamil name, or source..."
                className="flex-1 px-4 py-2 rounded-xl bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 text-xs"
              />
              <button type="submit" className="px-4 py-2 rounded-xl bg-slate-800 text-white text-xs font-bold">
                Search
              </button>
            </form>
            <button
              onClick={openAddFood}
              className="px-4 py-2 rounded-xl bg-brand-500 hover:bg-brand-600 text-white text-xs font-bold inline-flex items-center gap-1.5"
            >
              <Plus className="w-4 h-4" />
              <span>Add Food</span>
            </button>
          </div>

          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead>
                <tr className="border-b border-slate-200 dark:border-slate-800 text-slate-500 uppercase text-[10px]">
                  <th className="py-2.5 pr-3">Food</th>
                  <th className="py-2.5 pr-3">Category &amp; Region</th>
                  <th className="py-2.5 pr-3">Macros</th>
                  <th className="py-2.5 pr-3">Verified</th>
                  <th className="py-2.5 pr-3">Data Source</th>
                  <th className="py-2.5 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                {foods.map((f) => (
                  <tr key={f.id}>
                    <td className="py-2.5 pr-3">
                      <div className="flex items-center gap-2.5">
                        <img
                          src={f.image_url || '/food-placeholder.svg'}
                          onError={(e) => {
                            e.currentTarget.src = '/food-placeholder.svg';
                          }}
                          alt={f.name}
                          className="w-9 h-9 rounded-lg object-cover shrink-0"
                        />
                        <div>
                          <p className="font-bold text-slate-900 dark:text-white">{f.name}</p>
                          <p className="text-[11px] text-slate-500">{f.tamil_name || f.serving_size}</p>
                        </div>
                      </div>
                    </td>
                    <td className="py-2.5 pr-3">
                      <p className="font-semibold">{f.category}</p>
                      <p className="text-[11px] text-slate-500">{f.region_origin}</p>
                    </td>
                    <td className="py-2.5 pr-3">
                      {f.calories} kcal &bull; {f.protein}g P &bull; {f.carbs}g C &bull; {f.fats}g F
                    </td>
                    <td className="py-2.5 pr-3">
                      <span
                        className={`px-2 py-0.5 rounded-full text-[10px] font-bold ${
                          f.is_verified ? 'bg-emerald-100 text-emerald-700' : 'bg-amber-100 text-amber-800'
                        }`}
                      >
                        {f.is_verified ? 'Verified' : 'Estimated'}
                      </span>
                    </td>
                    <td className="py-2.5 pr-3 text-slate-500 max-w-[180px] truncate">{f.nutrition_source}</td>
                    <td className="py-2.5 text-right space-x-1.5 whitespace-nowrap">
                      <button
                        onClick={() => openEditFood(f)}
                        className="p-1.5 rounded-lg bg-slate-100 dark:bg-slate-800 hover:text-brand-500"
                        title="Edit Food"
                      >
                        <Edit3 className="w-3.5 h-3.5" />
                      </button>
                      <button
                        onClick={() => handleDeleteFood(f)}
                        className="p-1.5 rounded-lg bg-slate-100 dark:bg-slate-800 hover:text-red-500"
                        title="Delete Food"
                      >
                        <Trash2 className="w-3.5 h-3.5" />
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* SCANNER ANALYTICS */}
      {section === 'analytics' && analytics && (
        <div className="space-y-6">
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
            <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-2xl p-4">
              <p className="text-[11px] font-bold text-slate-500 uppercase">Successful Scans</p>
              <p className="text-2xl font-extrabold text-emerald-600 mt-1">{analytics.successful_scans}</p>
            </div>
            <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-2xl p-4">
              <p className="text-[11px] font-bold text-slate-500 uppercase">Uncertain / Needs Confirm</p>
              <p className="text-2xl font-extrabold text-amber-600 mt-1">{analytics.uncertain_scans}</p>
            </div>
            <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-2xl p-4">
              <p className="text-[11px] font-bold text-slate-500 uppercase">Failed Scans</p>
              <p className="text-2xl font-extrabold text-red-600 mt-1">{analytics.failed_scans}</p>
            </div>
            <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-2xl p-4">
              <p className="text-[11px] font-bold text-slate-500 uppercase">Avg Recognition Confidence</p>
              <p className="text-2xl font-extrabold text-sky-600 mt-1">{analytics.avg_confidence_pct}%</p>
            </div>
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-2xl p-5 space-y-3">
              <h3 className="font-extrabold text-sm">Frequently Scanned Foods</h3>
              {analytics.frequently_scanned_foods.length === 0 ? (
                <p className="text-xs text-slate-500">No scans recorded yet.</p>
              ) : (
                <div className="space-y-2">
                  {analytics.frequently_scanned_foods.map((item, idx) => (
                    <div key={idx} className="flex justify-between items-center p-2.5 rounded-xl bg-slate-50 dark:bg-slate-800 text-xs">
                      <span className="font-bold truncate pr-2">{item.name}</span>
                      <span className="px-2 py-0.5 rounded-full bg-brand-100 text-brand-700 font-extrabold shrink-0">
                        {item.count} scans
                      </span>
                    </div>
                  ))}
                </div>
              )}
            </div>

            <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-2xl p-5 space-y-3">
              <h3 className="font-extrabold text-sm">Popular Categories</h3>
              <div className="space-y-2">
                {analytics.popular_categories.map((cat, idx) => (
                  <div key={idx} className="flex justify-between items-center p-2.5 rounded-xl bg-slate-50 dark:bg-slate-800 text-xs">
                    <span className="font-bold truncate pr-2">{cat.category}</span>
                    <span className="px-2 py-0.5 rounded-full bg-sky-100 text-sky-700 font-extrabold shrink-0">
                      {cat.count}
                    </span>
                  </div>
                ))}
              </div>
            </div>
          </div>

          <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-2xl p-5 space-y-3">
            <h3 className="font-extrabold text-sm">Recent Scan Activities</h3>
            {analytics.recent_scans.length === 0 ? (
              <p className="text-xs text-slate-500">No scan activity recorded yet.</p>
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full text-left text-xs">
                  <thead>
                    <tr className="border-b border-slate-200 dark:border-slate-800 text-slate-500 text-[10px] uppercase">
                      <th className="py-2 pr-3">User</th>
                      <th className="py-2 pr-3">Food</th>
                      <th className="py-2 pr-3">Category</th>
                      <th className="py-2 pr-3">Status</th>
                      <th className="py-2 pr-3">Confidence</th>
                      <th className="py-2">Time</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                    {analytics.recent_scans.map((s) => (
                      <tr key={s.id}>
                        <td className="py-2.5 pr-3 font-semibold">{s.user_name}</td>
                        <td className="py-2.5 pr-3 font-bold">{s.identified_food}</td>
                        <td className="py-2.5 pr-3">{s.food_category}</td>
                        <td className="py-2.5 pr-3 capitalize">{s.scan_status}</td>
                        <td className="py-2.5 pr-3">{s.confidence}%</td>
                        <td className="py-2.5 text-slate-500">
                          {s.scanned_at ? new Date(s.scanned_at).toLocaleString() : '-'}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        </div>
      )}

      {/* User Activity Modal */}
      {selectedActivity && (
        <div className="fixed inset-0 z-50 bg-slate-950/70 backdrop-blur-sm flex items-center justify-center p-4">
          <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-2xl max-w-lg w-full p-5 space-y-4 max-h-[85vh] overflow-y-auto text-xs">
            <div className="flex justify-between items-center">
              <h3 className="font-extrabold text-sm">
                User Activity: {selectedActivity.user.full_name} (#{selectedActivity.user.id})
              </h3>
              <button onClick={() => setSelectedActivity(null)}>
                <X className="w-4 h-4" />
              </button>
            </div>
            <div className="p-3 rounded-xl bg-slate-50 dark:bg-slate-800 space-y-1">
              <p><strong>Email:</strong> {selectedActivity.user.email}</p>
              <p><strong>Status:</strong> {selectedActivity.user.account_status} &bull; <strong>Role:</strong> {selectedActivity.user.role}</p>
              <p><strong>Registered:</strong> {selectedActivity.user.created_at ? new Date(selectedActivity.user.created_at).toLocaleString() : '-'}</p>
              <p><strong>Last Login:</strong> {selectedActivity.user.last_login ? new Date(selectedActivity.user.last_login).toLocaleString() : 'Never'}</p>
            </div>
            <div className="space-y-2">
              <h4 className="font-extrabold">Scan History ({selectedActivity.scans.length})</h4>
              {selectedActivity.scans.length === 0 ? (
                <p className="text-slate-500">No scans for this user.</p>
              ) : (
                selectedActivity.scans.map((sc) => (
                  <div key={sc.id} className="p-2.5 rounded-xl bg-slate-50 dark:bg-slate-800 flex justify-between">
                    <span className="font-bold">{sc.identified_food}</span>
                    <span className="text-slate-500">{sc.calories} kcal &bull; {sc.protein}g P</span>
                  </div>
                ))
              )}
            </div>
          </div>
        </div>
      )}

      {/* Add / Edit Food Modal (All 24 Nutrients + Image Upload) */}
      {foodModalOpen && (
        <div className="fixed inset-0 z-50 bg-slate-950/70 backdrop-blur-sm flex items-center justify-center p-4">
          <form
            onSubmit={handleSaveFood}
            className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-2xl max-w-3xl w-full p-6 space-y-4 max-h-[90vh] overflow-y-auto text-xs"
          >
            <div className="flex justify-between items-center">
              <h3 className="font-extrabold text-base">{editingFoodId ? 'Edit Food Record' : 'Add New Food'}</h3>
              <button type="button" onClick={() => setFoodModalOpen(false)}>
                <X className="w-4 h-4" />
              </button>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
              <div>
                <label className="font-bold text-slate-500">Food Name *</label>
                <input required value={foodForm.name} onChange={(e) => setFoodForm({ ...foodForm, name: e.target.value })} className="w-full mt-1 px-3 py-2 rounded-xl bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700" />
              </div>
              <div>
                <label className="font-bold text-slate-500">Tamil Name</label>
                <input value={foodForm.tamil_name} onChange={(e) => setFoodForm({ ...foodForm, tamil_name: e.target.value })} className="w-full mt-1 px-3 py-2 rounded-xl bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700" />
              </div>
              <div>
                <label className="font-bold text-slate-500">Regional Names (comma separated)</label>
                <input value={foodForm.regional_names_text} onChange={(e) => setFoodForm({ ...foodForm, regional_names_text: e.target.value })} className="w-full mt-1 px-3 py-2 rounded-xl bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700" />
              </div>
              <div>
                <label className="font-bold text-slate-500">Category</label>
                <select value={foodForm.category} onChange={(e) => setFoodForm({ ...foodForm, category: e.target.value })} className="w-full mt-1 px-3 py-2 rounded-xl bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700">
                  {ALL_24_CATEGORIES.map((c) => (
                    <option key={c} value={c}>{c}</option>
                  ))}
                </select>
              </div>
              <div>
                <label className="font-bold text-slate-500">Region Origin</label>
                <input value={foodForm.region_origin} onChange={(e) => setFoodForm({ ...foodForm, region_origin: e.target.value })} className="w-full mt-1 px-3 py-2 rounded-xl bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700" />
              </div>
              <div>
                <label className="font-bold text-slate-500">Serving Size</label>
                <input value={foodForm.serving_size} onChange={(e) => setFoodForm({ ...foodForm, serving_size: e.target.value })} className="w-full mt-1 px-3 py-2 rounded-xl bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700" />
              </div>
              <div>
                <label className="font-bold text-slate-500">Serving Weight (g)</label>
                <input type="number" step="0.1" value={foodForm.serving_weight_g} onChange={(e) => setFoodForm({ ...foodForm, serving_weight_g: e.target.value })} className="w-full mt-1 px-3 py-2 rounded-xl bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700" />
              </div>
              <div>
                <label className="font-bold text-slate-500">Preparation</label>
                <select value={foodForm.weight_status} onChange={(e) => setFoodForm({ ...foodForm, weight_status: e.target.value })} className="w-full mt-1 px-3 py-2 rounded-xl bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700">
                  <option value="raw">raw</option>
                  <option value="cooked">cooked</option>
                  <option value="fried">fried</option>
                  <option value="processed">processed</option>
                  <option value="dry">dry</option>
                </select>
              </div>
              <div>
                <label className="font-bold text-slate-500">Dietary Type</label>
                <select value={foodForm.dietary_type} onChange={(e) => setFoodForm({ ...foodForm, dietary_type: e.target.value })} className="w-full mt-1 px-3 py-2 rounded-xl bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700">
                  <option value="vegetarian">vegetarian</option>
                  <option value="vegan">vegan</option>
                  <option value="egg-based">egg-based</option>
                  <option value="non-vegetarian">non-vegetarian</option>
                </select>
              </div>
            </div>

            <div className="grid grid-cols-2 sm:grid-cols-4 gap-2.5 pt-2 border-t border-slate-100 dark:border-slate-800">
              {[
                ['calories', 'Calories (kcal)'],
                ['protein', 'Protein (g)'],
                ['carbs', 'Carbs (g)'],
                ['fiber', 'Fiber (g)'],
                ['sugar', 'Sugar (g)'],
                ['fats', 'Total Fat (g)'],
                ['saturated_fat', 'Sat Fat (g)'],
                ['trans_fat', 'Trans Fat (g)'],
                ['mufa', 'MUFA (g)'],
                ['pufa', 'PUFA (g)'],
                ['cholesterol_mg', 'Cholesterol (mg)'],
                ['sodium_mg', 'Sodium (mg)'],
                ['potassium_mg', 'Potassium (mg)'],
                ['calcium_mg', 'Calcium (mg)'],
                ['iron_mg', 'Iron (mg)'],
                ['magnesium_mg', 'Magnesium (mg)'],
                ['zinc_mg', 'Zinc (mg, opt)'],
                ['vitamin_a_mcg', 'Vit A (mcg)'],
                ['vitamin_b_mg', 'Vit B (mg, opt)'],
                ['vitamin_b12_mcg', 'Vit B12 (mcg)'],
                ['vitamin_c_mg', 'Vit C (mg)'],
                ['vitamin_d_iu', 'Vit D (IU)'],
                ['vitamin_e_mg', 'Vit E (mg, opt)'],
                ['vitamin_k_mcg', 'Vit K (mcg, opt)'],
                ['water_g', 'Water (g, opt)'],
              ].map(([key, label]) => (
                <div key={key}>
                  <label className="text-[10px] font-bold text-slate-500">{label}</label>
                  <input
                    type="number"
                    step="0.01"
                    value={foodForm[key]}
                    onChange={(e) => setFoodForm({ ...foodForm, [key]: e.target.value })}
                    className="w-full mt-0.5 px-2.5 py-1.5 rounded-lg bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700"
                  />
                </div>
              ))}
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 pt-2 border-t border-slate-100 dark:border-slate-800">
              <div>
                <label className="font-bold text-slate-500">Data Source *</label>
                <input required value={foodForm.nutrition_source} onChange={(e) => setFoodForm({ ...foodForm, nutrition_source: e.target.value })} className="w-full mt-1 px-3 py-2 rounded-xl bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700" />
              </div>
              <div className="flex items-end pb-2">
                <label className="inline-flex items-center gap-2 font-bold cursor-pointer">
                  <input type="checkbox" checked={foodForm.is_verified} onChange={(e) => setFoodForm({ ...foodForm, is_verified: e.target.checked })} className="rounded" />
                  <span>Verified Food Record</span>
                </label>
              </div>
              <div className="sm:col-span-2 space-y-2">
                <label className="font-bold text-slate-500">Food Image URL or Upload Image</label>
                <div className="flex flex-col sm:flex-row gap-2">
                  <input
                    value={foodForm.image_url}
                    onChange={(e) => setFoodForm({ ...foodForm, image_url: e.target.value })}
                    placeholder="https://... or upload image file"
                    className="flex-1 px-3 py-2 rounded-xl bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700"
                  />
                  <label className="px-3.5 py-2 rounded-xl bg-slate-100 dark:bg-slate-800 hover:bg-slate-200 font-bold inline-flex items-center gap-1.5 cursor-pointer shrink-0">
                    <Upload className="w-3.5 h-3.5" />
                    <span>{uploadingImg ? 'Uploading...' : 'Upload Image'}</span>
                    <input type="file" accept="image/*" onChange={handleImageUpload} className="hidden" />
                  </label>
                </div>
              </div>
            </div>

            <div className="flex justify-end gap-2 pt-2">
              <button type="button" onClick={() => setFoodModalOpen(false)} className="px-4 py-2 rounded-xl font-bold">
                Cancel
              </button>
              <button type="submit" className="px-5 py-2 rounded-xl bg-brand-500 text-white font-bold">
                Save Food
              </button>
            </div>
          </form>
        </div>
      )}
    </div>
  );
}
