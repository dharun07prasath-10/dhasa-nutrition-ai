const rawApiUrl = (import.meta.env.VITE_API_URL || '').trim().replace(/\/+$/, '');
const BASE_URL = rawApiUrl
  ? rawApiUrl.endsWith('/api')
    ? rawApiUrl
    : `${rawApiUrl}/api`
  : '/api';

export function getApiBaseUrl() {
  return BASE_URL;
}

function getAuthHeader() {
  const token = localStorage.getItem('ai_fitness_token');
  return token ? { Authorization: `Bearer ${token}` } : {};
}

async function handleResponse(response) {
  if (!response.ok) {
    let errorMsg = `Request failed (${response.status})`;
    try {
      const err = await response.json();
      if (Array.isArray(err.detail)) {
        errorMsg = err.detail.map((d) => d.msg || JSON.stringify(d)).join(', ');
      } else {
        errorMsg = err.detail || err.message || errorMsg;
      }
    } catch {
      // keep fallback status message
    }
    const error = new Error(errorMsg);
    error.status = response.status;
    throw error;
  }
  return response.json();
}

export const api = {
  // Health
  health: () => fetch(`${BASE_URL}/health`).then(handleResponse),

  // Auth
  signup: (data) =>
    fetch(`${BASE_URL}/auth/signup`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(data),
    }).then(handleResponse),

  register: (data) =>
    fetch(`${BASE_URL}/auth/register`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(data),
    }).then(handleResponse),

  login: (data) =>
    fetch(`${BASE_URL}/auth/login`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(data),
    }).then(handleResponse),

  logout: () =>
    fetch(`${BASE_URL}/auth/logout`, {
      method: 'POST',
      headers: { ...getAuthHeader() },
    }).then(handleResponse),

  getProfile: () =>
    fetch(`${BASE_URL}/auth/me`, {
      headers: { ...getAuthHeader() },
    }).then(handleResponse),

  updateProfile: (data) =>
    fetch(`${BASE_URL}/auth/me`, {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json', ...getAuthHeader() },
      body: JSON.stringify(data),
    }).then(handleResponse),

  // Global Food Search & Catalogue
  getFoodRegions: () =>
    fetch(`${BASE_URL}/foods/meta/regions`, {
      headers: { ...getAuthHeader() },
    }).then(handleResponse),

  getFoods: (params = {}) => {
    const cleanParams = Object.fromEntries(
      Object.entries(params).filter(([, v]) => v !== undefined && v !== null && v !== '')
    );
    const qs = new URLSearchParams(cleanParams).toString();
    return fetch(`${BASE_URL}/foods${qs ? `?${qs}` : ''}`, {
      headers: { ...getAuthHeader() },
    }).then(handleResponse);
  },

  getFoodById: (id) =>
    fetch(`${BASE_URL}/foods/${id}`, {
      headers: { ...getAuthHeader() },
    }).then(handleResponse),

  adjustFoodPrice: (foodId, newPrice) =>
    fetch(`${BASE_URL}/foods/adjust-price`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', ...getAuthHeader() },
      body: JSON.stringify({ food_id: foodId, new_cost_per_serving_inr: newPrice }),
    }).then(handleResponse),

  recalculateServing: (recipeId, servings) =>
    fetch(`${BASE_URL}/foods/recalculate-serving`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', ...getAuthHeader() },
      body: JSON.stringify({ recipe_id: recipeId, servings }),
    }).then(handleResponse),

  // Recipes
  getRecipes: () =>
    fetch(`${BASE_URL}/recipes`, {
      headers: { ...getAuthHeader() },
    }).then(handleResponse),

  getRecipeById: (id) =>
    fetch(`${BASE_URL}/recipes/${id}`, {
      headers: { ...getAuthHeader() },
    }).then(handleResponse),

  saveFavorite: (recipeId) =>
    fetch(`${BASE_URL}/recipes/save/${recipeId}`, {
      method: 'POST',
      headers: { ...getAuthHeader() },
    }).then(handleResponse),

  getFavorites: () =>
    fetch(`${BASE_URL}/recipes/favorites/list`, {
      headers: { ...getAuthHeader() },
    }).then(handleResponse),

  removeFavorite: (recipeId) =>
    fetch(`${BASE_URL}/recipes/favorites/${recipeId}`, {
      method: 'DELETE',
      headers: { ...getAuthHeader() },
    }).then(handleResponse),

  // Scanner
  scanImage: (formData) =>
    fetch(`${BASE_URL}/scanner/scan-image`, {
      method: 'POST',
      headers: { ...getAuthHeader() },
      body: formData,
    }).then(handleResponse),

  scanText: (formData) =>
    fetch(`${BASE_URL}/scanner/scan-text`, {
      method: 'POST',
      headers: { ...getAuthHeader() },
      body: formData,
    }).then(handleResponse),

  confirmPlate: (payload) =>
    fetch(`${BASE_URL}/scanner/confirm-plate`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', ...getAuthHeader() },
      body: JSON.stringify(payload),
    }).then(handleResponse),

  getScanHistory: () =>
    fetch(`${BASE_URL}/scanner/history`, {
      headers: { ...getAuthHeader() },
    }).then(handleResponse),

  deleteScanHistory: (scanId) =>
    fetch(`${BASE_URL}/scanner/history/${scanId}`, {
      method: 'DELETE',
      headers: { ...getAuthHeader() },
    }).then(handleResponse),

  // Recommendations
  getRecommendations: (preferences) =>
    fetch(`${BASE_URL}/recommendations`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', ...getAuthHeader() },
      body: JSON.stringify(preferences),
    }).then(handleResponse),

  // Diet Chart Generator
  generateDietChart: (criteria) =>
    fetch(`${BASE_URL}/diet-charts/generate`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', ...getAuthHeader() },
      body: JSON.stringify(criteria),
    }).then(handleResponse),

  replaceDietChartMeal: (payload) =>
    fetch(`${BASE_URL}/diet-charts/replace-meal`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', ...getAuthHeader() },
      body: JSON.stringify(payload),
    }).then(handleResponse),

  saveDietChart: (payload) =>
    fetch(`${BASE_URL}/diet-charts`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', ...getAuthHeader() },
      body: JSON.stringify(payload),
    }).then(handleResponse),

  getDietCharts: () =>
    fetch(`${BASE_URL}/diet-charts`, {
      headers: { ...getAuthHeader() },
    }).then(handleResponse),

  deleteDietChart: (id) =>
    fetch(`${BASE_URL}/diet-charts/${id}`, {
      method: 'DELETE',
      headers: { ...getAuthHeader() },
    }).then(handleResponse),

  // 7-Day Meal Planner
  generateMealPlan: (criteria) =>
    fetch(`${BASE_URL}/meal-plans/generate`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', ...getAuthHeader() },
      body: JSON.stringify(criteria),
    }).then(handleResponse),

  saveMealPlan: (plan) =>
    fetch(`${BASE_URL}/meal-plans/save`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', ...getAuthHeader() },
      body: JSON.stringify(plan),
    }).then(handleResponse),

  getUserMealPlans: () =>
    fetch(`${BASE_URL}/meal-plans`, {
      headers: { ...getAuthHeader() },
    }).then(handleResponse),

  // Shopping List
  getShoppingList: () =>
    fetch(`${BASE_URL}/shopping-lists`, {
      headers: { ...getAuthHeader() },
    }).then(handleResponse),

  addShoppingItem: (item) =>
    fetch(`${BASE_URL}/shopping-lists`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', ...getAuthHeader() },
      body: JSON.stringify(item),
    }).then(handleResponse),

  addFromRecipe: (recipeId) =>
    fetch(`${BASE_URL}/shopping-lists/from-recipe/${recipeId}`, {
      method: 'POST',
      headers: { ...getAuthHeader() },
    }).then(handleResponse),

  addBulkGrocery: (items) =>
    fetch(`${BASE_URL}/shopping-lists/bulk`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', ...getAuthHeader() },
      body: JSON.stringify(items),
    }).then(handleResponse),

  toggleShoppingItem: (id) =>
    fetch(`${BASE_URL}/shopping-lists/${id}/toggle`, {
      method: 'PATCH',
      headers: { ...getAuthHeader() },
    }).then(handleResponse),

  deleteShoppingItem: (id) =>
    fetch(`${BASE_URL}/shopping-lists/${id}`, {
      method: 'DELETE',
      headers: { ...getAuthHeader() },
    }).then(handleResponse),

  clearCompletedShopping: () =>
    fetch(`${BASE_URL}/shopping-lists/clear/completed`, {
      method: 'DELETE',
      headers: { ...getAuthHeader() },
    }).then(handleResponse),

  // Daily Tracker
  getDailySummary: (date) => {
    const url = date ? `${BASE_URL}/tracker/summary?date=${date}` : `${BASE_URL}/tracker/summary`;
    return fetch(url, {
      headers: { ...getAuthHeader() },
    }).then(handleResponse);
  },

  logMealItem: (item) =>
    fetch(`${BASE_URL}/tracker/log`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', ...getAuthHeader() },
      body: JSON.stringify(item),
    }).then(handleResponse),

  deleteLoggedItem: (id) =>
    fetch(`${BASE_URL}/tracker/item/${id}`, {
      method: 'DELETE',
      headers: { ...getAuthHeader() },
    }).then(handleResponse),

  updateWaterIntake: (glasses, date) => {
    const qs = new URLSearchParams({ glasses, ...(date && { date }) }).toString();
    return fetch(`${BASE_URL}/tracker/water?${qs}`, {
      method: 'POST',
      headers: { ...getAuthHeader() },
    }).then(handleResponse);
  },

  // DHASA AI Assistant
  assistantChat: (message, sessionId = 'default', scanContextId = null) =>
    fetch(`${BASE_URL}/assistant/chat`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', ...getAuthHeader() },
      body: JSON.stringify({
        message,
        session_id: sessionId,
        ...(scanContextId ? { scan_context_id: scanContextId } : {}),
      }),
    }).then(handleResponse),

  getAssistantHistory: (sessionId = 'default') =>
    fetch(`${BASE_URL}/assistant/history?session_id=${encodeURIComponent(sessionId)}`, {
      headers: { ...getAuthHeader() },
    }).then(handleResponse),

  clearAssistantHistory: (sessionId = 'default') =>
    fetch(`${BASE_URL}/assistant/history?session_id=${encodeURIComponent(sessionId)}`, {
      method: 'DELETE',
      headers: { ...getAuthHeader() },
    }).then(handleResponse),

  // Admin Management
  getAdminStats: () =>
    fetch(`${BASE_URL}/admin/stats`, {
      headers: { ...getAuthHeader() },
    }).then(handleResponse),

  getAdminAnalytics: () =>
    fetch(`${BASE_URL}/admin/analytics`, {
      headers: { ...getAuthHeader() },
    }).then(handleResponse),

  getAdminUsers: (paramsOrSearch = '') => {
    let qs = '';
    if (typeof paramsOrSearch === 'string') {
      qs = paramsOrSearch ? `search=${encodeURIComponent(paramsOrSearch)}` : '';
    } else if (paramsOrSearch && typeof paramsOrSearch === 'object') {
      const clean = Object.fromEntries(
        Object.entries(paramsOrSearch).filter(([, v]) => v !== undefined && v !== null && v !== '')
      );
      qs = new URLSearchParams(clean).toString();
    }
    return fetch(`${BASE_URL}/admin/users${qs ? `?${qs}` : ''}`, {
      headers: { ...getAuthHeader() },
    }).then(handleResponse);
  },

  getAdminUserActivity: (userId) =>
    fetch(`${BASE_URL}/admin/users/${userId}/activity`, {
      headers: { ...getAuthHeader() },
    }).then(handleResponse),

  adminUploadImage: (file) => {
    const fd = new FormData();
    fd.append('file', file);
    return fetch(`${BASE_URL}/admin/upload-image`, {
      method: 'POST',
      headers: { ...getAuthHeader() },
      body: fd,
    }).then(handleResponse);
  },

  updateAdminUser: (userId, payload) =>
    fetch(`${BASE_URL}/admin/users/${userId}`, {
      method: 'PATCH',
      headers: { 'Content-Type': 'application/json', ...getAuthHeader() },
      body: JSON.stringify(payload),
    }).then(handleResponse),

  adminCreateFood: (payload) =>
    fetch(`${BASE_URL}/admin/foods`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', ...getAuthHeader() },
      body: JSON.stringify(payload),
    }).then(handleResponse),

  adminUpdateFood: (foodId, payload) =>
    fetch(`${BASE_URL}/admin/foods/${foodId}`, {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json', ...getAuthHeader() },
      body: JSON.stringify(payload),
    }).then(handleResponse),

  adminDeleteFood: (foodId) =>
    fetch(`${BASE_URL}/admin/foods/${foodId}`, {
      method: 'DELETE',
      headers: { ...getAuthHeader() },
    }).then(handleResponse),
};
