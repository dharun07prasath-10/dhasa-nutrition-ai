import React, { useState, useEffect } from 'react';
import { api } from '../services/api';
import {
  ShieldCheck,
  Users,
  Utensils,
  Search,
  Plus,
  Edit3,
  Trash2,
  X,
  CheckCircle2,
  AlertCircle,
} from 'lucide-react';

const EMPTY_FOOD_FORM = {
  name: '',
  tamil_name: '',
  region_origin: 'India',
  category: 'Global & Regional Meals',
  serving_size: '100g (cooked)',
  serving_weight_g: 100,
  dietary_type: 'vegetarian',
  calories: 150,
  protein: 8,
  carbs: 20,
  fats: 4,
  fiber: 3,
  saturated_fat: 1,
  mufa: 1.5,
  pufa: 1,
  sugar: 1,
  sodium_mg: 120,
  cost_per_serving_inr: 20,
  cuisine: 'Indian',
  nutrition_source: 'USDA FoodData Central',
  is_verified: true,
  image_url: '',
};

export default function AdminDashboard() {
  const [section, setSection] = useState('users'); // 'users' | 'foods'
  const [stats, setStats] = useState(null);
  const [users, setUsers] = useState([]);
  const [userSearch, setUserSearch] = useState('');
  const [foods, setFoods] = useState([]);
  const [foodSearch, setFoodSearch] = useState('');
  const [selectedUser, setSelectedUser] = useState(null);

  const [foodModalOpen, setFoodModalOpen] = useState(false);
  const [editingFoodId, setEditingFoodId] = useState(null);
  const [foodForm, setFoodForm] = useState(EMPTY_FOOD_FORM);
  const [notice, setNotice] = useState('');
  const [error, setError] = useState('');

  const loadAll = async () => {
    try {
      const [s, u, f] = await Promise.all([
        api.getAdminStats(),
        api.getAdminUsers(userSearch),
        api.getFoods(foodSearch ? { search: foodSearch } : {}),
      ]);
      setStats(s);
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
    e.preventDefault();
    try {
      setUsers(await api.getAdminUsers(userSearch));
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

  const handleToggleUserStatus = async (u) => {
    const nextStatus = u.account_status === 'active' ? 'suspended' : 'active';
    try {
      const updated = await api.updateAdminUser(u.id, { account_status: nextStatus });
      setUsers((prev) => prev.map((x) => (x.id === updated.id ? updated : x)));
      if (selectedUser?.id === updated.id) setSelectedUser(updated);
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
    setFoodForm({
      name: food.name,
      tamil_name: food.tamil_name || '',
      region_origin: food.region_origin || 'India',
      category: food.category || '',
      serving_size: food.serving_size || '100g',
      serving_weight_g: food.serving_weight_g || 100,
      dietary_type: food.dietary_type || 'vegetarian',
      calories: food.calories,
      protein: food.protein,
      carbs: food.carbs,
      fats: food.fats,
      fiber: food.fiber,
      saturated_fat: food.saturated_fat,
      mufa: food.mufa,
      pufa: food.pufa,
      sugar: food.sugar,
      sodium_mg: food.sodium_mg,
      cost_per_serving_inr: food.cost_per_serving_inr,
      cuisine: food.cuisine || 'Global',
      nutrition_source: food.nutrition_source || 'USDA FoodData Central',
      is_verified: Boolean(food.is_verified),
      image_url: food.image_url || '',
    });
    setFoodModalOpen(true);
  };

  const handleSaveFood = async (e) => {
    e.preventDefault();
    setError('');
    try {
      const payload = {
        ...foodForm,
        serving_weight_g: Number(foodForm.serving_weight_g),
        calories: Number(foodForm.calories),
        protein: Number(foodForm.protein),
        carbs: Number(foodForm.carbs),
        fats: Number(foodForm.fats),
        fiber: Number(foodForm.fiber),
        saturated_fat: Number(foodForm.saturated_fat),
        mufa: Number(foodForm.mufa),
        pufa: Number(foodForm.pufa),
        sugar: Number(foodForm.sugar),
        sodium_mg: Number(foodForm.sodium_mg),
        cost_per_serving_inr: Number(foodForm.cost_per_serving_inr),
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
      <div className="space-y-1">
        <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-emerald-100 dark:bg-emerald-950 text-emerald-700 dark:text-emerald-300 text-xs font-bold">
          <ShieldCheck className="w-3.5 h-3.5" />
          <span>Authorized Admin Console</span>
        </div>
        <h1 className="text-2xl sm:text-3xl font-extrabold text-slate-900 dark:text-white">
          DHASA AI Admin Dashboard
        </h1>
        <p className="text-xs sm:text-sm text-slate-500">
          Manage registered user accounts, food nutrition records, image mappings, and verified data sources.
        </p>
      </div>

      {/* Stats Summary */}
      {stats && (
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
          <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-2xl p-4">
            <p className="text-[11px] font-bold text-slate-500 uppercase">Total Registered Users</p>
            <p className="text-2xl font-extrabold text-slate-900 dark:text-white mt-1">{stats.total_users}</p>
            <p className="text-[11px] text-emerald-600 font-semibold">{stats.active_users} active / {stats.suspended_users} suspended</p>
          </div>
          <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-2xl p-4">
            <p className="text-[11px] font-bold text-slate-500 uppercase">Food Database Records</p>
            <p className="text-2xl font-extrabold text-slate-900 dark:text-white mt-1">{stats.total_foods}</p>
            <p className="text-[11px] text-sky-600 font-semibold">{stats.verified_foods} verified entries</p>
          </div>
          <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-2xl p-4">
            <p className="text-[11px] font-bold text-slate-500 uppercase">Total Scans</p>
            <p className="text-2xl font-extrabold text-slate-900 dark:text-white mt-1">{stats.total_scans}</p>
          </div>
          <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-2xl p-4">
            <p className="text-[11px] font-bold text-slate-500 uppercase">Saved Diet Charts</p>
            <p className="text-2xl font-extrabold text-slate-900 dark:text-white mt-1">{stats.total_diet_charts}</p>
          </div>
        </div>
      )}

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

      {/* Section Switch */}
      <div className="flex gap-2">
        <button
          onClick={() => setSection('users')}
          className={`px-4 py-2 rounded-xl text-xs font-bold inline-flex items-center gap-2 ${
            section === 'users'
              ? 'bg-brand-500 text-white'
              : 'bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800'
          }`}
        >
          <Users className="w-4 h-4" />
          <span>User Management ({users.length})</span>
        </button>
        <button
          onClick={() => setSection('foods')}
          className={`px-4 py-2 rounded-xl text-xs font-bold inline-flex items-center gap-2 ${
            section === 'foods'
              ? 'bg-brand-500 text-white'
              : 'bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800'
          }`}
        >
          <Utensils className="w-4 h-4" />
          <span>Food Database Management ({foods.length})</span>
        </button>
      </div>

      {/* USERS TAB */}
      {section === 'users' && (
        <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-2xl p-5 space-y-4">
          <form onSubmit={searchUsers} className="flex gap-2">
            <div className="relative flex-1">
              <Search className="w-4 h-4 text-slate-400 absolute left-3.5 top-1/2 -translate-y-1/2" />
              <input
                type="text"
                value={userSearch}
                onChange={(e) => setUserSearch(e.target.value)}
                placeholder="Search users by name or email..."
                className="w-full pl-10 pr-4 py-2 rounded-xl bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 text-xs"
              />
            </div>
            <button type="submit" className="px-4 py-2 rounded-xl bg-brand-500 text-white text-xs font-bold">
              Search
            </button>
          </form>

          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead>
                <tr className="border-b border-slate-200 dark:border-slate-800 text-slate-500 uppercase text-[10px]">
                  <th className="py-2.5 pr-3">ID</th>
                  <th className="py-2.5 pr-3">Full Name</th>
                  <th className="py-2.5 pr-3">Email</th>
                  <th className="py-2.5 pr-3">Role</th>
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
                    <td className="py-3 text-right space-x-2">
                      <button
                        onClick={() => setSelectedUser(u)}
                        className="px-2.5 py-1 rounded-lg bg-slate-100 dark:bg-slate-800 font-bold"
                      >
                        Details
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

      {/* FOODS TAB */}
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
                  <th className="py-2.5 pr-3">Region</th>
                  <th className="py-2.5 pr-3">Macros (Kcal / P / C / F)</th>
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
                          <p className="text-[11px] text-slate-500">{f.tamil_name || f.category}</p>
                        </div>
                      </div>
                    </td>
                    <td className="py-2.5 pr-3">{f.region_origin}</td>
                    <td className="py-2.5 pr-3">
                      {f.calories} kcal &bull; {f.protein}g P &bull; {f.carbs}g C &bull; {f.fats}g F
                    </td>
                    <td className="py-2.5 pr-3 text-slate-500 max-w-[200px] truncate">{f.nutrition_source}</td>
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

      {/* User Details Modal (Never exposes passwords) */}
      {selectedUser && (
        <div className="fixed inset-0 z-50 bg-slate-950/70 backdrop-blur-sm flex items-center justify-center p-4">
          <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-2xl max-w-md w-full p-5 space-y-3 text-xs">
            <div className="flex justify-between items-center">
              <h3 className="font-extrabold text-sm">User Record #{selectedUser.id}</h3>
              <button onClick={() => setSelectedUser(null)}>
                <X className="w-4 h-4" />
              </button>
            </div>
            <p><strong>Full Name:</strong> {selectedUser.full_name}</p>
            <p><strong>Email:</strong> {selectedUser.email}</p>
            <p><strong>Role:</strong> {selectedUser.role}</p>
            <p><strong>Status:</strong> {selectedUser.account_status}</p>
            <p><strong>Registered:</strong> {selectedUser.created_at ? new Date(selectedUser.created_at).toLocaleString() : '-'}</p>
            <p><strong>Last Login:</strong> {selectedUser.last_login ? new Date(selectedUser.last_login).toLocaleString() : 'Never'}</p>
            <p><strong>Activity:</strong> {selectedUser.scan_count} scans &bull; {selectedUser.diet_chart_count} saved diet charts</p>
          </div>
        </div>
      )}

      {/* Add / Edit Food Modal */}
      {foodModalOpen && (
        <div className="fixed inset-0 z-50 bg-slate-950/70 backdrop-blur-sm flex items-center justify-center p-4">
          <form
            onSubmit={handleSaveFood}
            className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-2xl max-w-2xl w-full p-6 space-y-4 max-h-[90vh] overflow-y-auto text-xs"
          >
            <div className="flex justify-between items-center">
              <h3 className="font-extrabold text-base">{editingFoodId ? 'Edit Food Record' : 'Add New Food'}</h3>
              <button type="button" onClick={() => setFoodModalOpen(false)}>
                <X className="w-4 h-4" />
              </button>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
              <div>
                <label className="font-bold text-slate-500">Food Name *</label>
                <input
                  required
                  value={foodForm.name}
                  onChange={(e) => setFoodForm({ ...foodForm, name: e.target.value })}
                  className="w-full mt-1 px-3 py-2 rounded-xl bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700"
                />
              </div>
              <div>
                <label className="font-bold text-slate-500">Tamil Name</label>
                <input
                  value={foodForm.tamil_name}
                  onChange={(e) => setFoodForm({ ...foodForm, tamil_name: e.target.value })}
                  className="w-full mt-1 px-3 py-2 rounded-xl bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700"
                />
              </div>
              <div>
                <label className="font-bold text-slate-500">Region Origin</label>
                <input
                  value={foodForm.region_origin}
                  onChange={(e) => setFoodForm({ ...foodForm, region_origin: e.target.value })}
                  className="w-full mt-1 px-3 py-2 rounded-xl bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700"
                />
              </div>
              <div>
                <label className="font-bold text-slate-500">Category</label>
                <input
                  value={foodForm.category}
                  onChange={(e) => setFoodForm({ ...foodForm, category: e.target.value })}
                  className="w-full mt-1 px-3 py-2 rounded-xl bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700"
                />
              </div>
              <div>
                <label className="font-bold text-slate-500">Serving Size</label>
                <input
                  value={foodForm.serving_size}
                  onChange={(e) => setFoodForm({ ...foodForm, serving_size: e.target.value })}
                  className="w-full mt-1 px-3 py-2 rounded-xl bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700"
                />
              </div>
              <div>
                <label className="font-bold text-slate-500">Dietary Type</label>
                <select
                  value={foodForm.dietary_type}
                  onChange={(e) => setFoodForm({ ...foodForm, dietary_type: e.target.value })}
                  className="w-full mt-1 px-3 py-2 rounded-xl bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700"
                >
                  <option value="vegetarian">vegetarian</option>
                  <option value="vegan">vegan</option>
                  <option value="egg-based">egg-based</option>
                  <option value="non-vegetarian">non-vegetarian</option>
                </select>
              </div>
              <div>
                <label className="font-bold text-slate-500">Calories (kcal)</label>
                <input type="number" step="0.1" value={foodForm.calories} onChange={(e) => setFoodForm({ ...foodForm, calories: e.target.value })} className="w-full mt-1 px-3 py-2 rounded-xl bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700" />
              </div>
              <div>
                <label className="font-bold text-slate-500">Protein (g)</label>
                <input type="number" step="0.1" value={foodForm.protein} onChange={(e) => setFoodForm({ ...foodForm, protein: e.target.value })} className="w-full mt-1 px-3 py-2 rounded-xl bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700" />
              </div>
              <div>
                <label className="font-bold text-slate-500">Carbs (g)</label>
                <input type="number" step="0.1" value={foodForm.carbs} onChange={(e) => setFoodForm({ ...foodForm, carbs: e.target.value })} className="w-full mt-1 px-3 py-2 rounded-xl bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700" />
              </div>
              <div>
                <label className="font-bold text-slate-500">Total Fat (g)</label>
                <input type="number" step="0.1" value={foodForm.fats} onChange={(e) => setFoodForm({ ...foodForm, fats: e.target.value })} className="w-full mt-1 px-3 py-2 rounded-xl bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700" />
              </div>
              <div>
                <label className="font-bold text-slate-500">Fiber (g)</label>
                <input type="number" step="0.1" value={foodForm.fiber} onChange={(e) => setFoodForm({ ...foodForm, fiber: e.target.value })} className="w-full mt-1 px-3 py-2 rounded-xl bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700" />
              </div>
              <div>
                <label className="font-bold text-slate-500">Saturated Fat (g)</label>
                <input type="number" step="0.1" value={foodForm.saturated_fat} onChange={(e) => setFoodForm({ ...foodForm, saturated_fat: e.target.value })} className="w-full mt-1 px-3 py-2 rounded-xl bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700" />
              </div>
              <div className="sm:col-span-2">
                <label className="font-bold text-slate-500">Data Source *</label>
                <input
                  required
                  value={foodForm.nutrition_source}
                  onChange={(e) => setFoodForm({ ...foodForm, nutrition_source: e.target.value })}
                  className="w-full mt-1 px-3 py-2 rounded-xl bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700"
                />
              </div>
              <div className="sm:col-span-2">
                <label className="font-bold text-slate-500">Image URL</label>
                <input
                  value={foodForm.image_url}
                  onChange={(e) => setFoodForm({ ...foodForm, image_url: e.target.value })}
                  placeholder="https://..."
                  className="w-full mt-1 px-3 py-2 rounded-xl bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700"
                />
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
