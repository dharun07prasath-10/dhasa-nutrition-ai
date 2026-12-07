import React, { useState, useCallback } from 'react';
import { useAuth } from './context/AuthContext';
import Navbar from './components/Navbar';
import Sidebar from './components/Sidebar';
import IntroAnimation from './components/IntroAnimation';
import AuthPage from './pages/AuthPage';
import Dashboard from './pages/Dashboard';
import FoodScanner from './pages/FoodScanner';
import ProteinExplorer from './pages/ProteinExplorer';
import RecipeDetail from './pages/RecipeDetail';
import Recommendations from './pages/Recommendations';
import MealPlanner from './pages/MealPlanner';
import CostComparison from './pages/CostComparison';
import ShoppingList from './pages/ShoppingList';
import SavedRecipes from './pages/SavedRecipes';
import AIAssistant from './pages/AIAssistant';
import UserProfile from './pages/UserProfile';
import ScanHistoryPage from './pages/ScanHistoryPage';
import DietChartPage from './pages/DietChartPage';
import AdminDashboard from './pages/AdminDashboard';

export default function App() {
  const { user, loading } = useAuth();
  const [showIntro, setShowIntro] = useState(() => {
    try {
      return !sessionStorage.getItem('dhasa_intro_seen');
    } catch {
      return true;
    }
  });
  const [activeTab, setActiveTab] = useState('scanner'); // Food Scanner as primary user focus
  const [selectedRecipeId, setSelectedRecipeId] = useState(83);
  const [assistantScanContextId, setAssistantScanContextId] = useState(null);
  const [isMobileOpen, setIsMobileOpen] = useState(false);

  const handleIntroComplete = useCallback(() => {
    try {
      sessionStorage.setItem('dhasa_intro_seen', '1');
    } catch {
      // ignore storage failure
    }
    setShowIntro(false);
  }, []);

  const handleReplayIntro = useCallback(() => {
    setShowIntro(true);
  }, []);

  const handleSelectRecipe = (id) => {
    setSelectedRecipeId(id);
    setActiveTab('recipe_detail');
  };

  const handleAskAssistantAboutScan = (scanId) => {
    setAssistantScanContextId(scanId);
    setActiveTab('assistant');
  };

  if (loading) {
    return (
      <div className="min-h-screen bg-[#04070d] text-white flex flex-col items-center justify-center gap-4">
        <div className="w-10 h-10 border-4 border-brand-500 border-t-transparent rounded-full animate-spin" />
        <p className="text-xs font-bold text-slate-400">Connecting to DHASA AI...</p>
      </div>
    );
  }

  if (!user) {
    if (showIntro) {
      return <IntroAnimation onComplete={handleIntroComplete} />;
    }
    return <AuthPage onReplayIntro={handleReplayIntro} />;
  }

  return (
    <div className="min-h-screen bg-slate-50 dark:bg-slate-950 text-slate-900 dark:text-slate-100 flex flex-col transition-colors">
      <Navbar
        onMenuToggle={() => setIsMobileOpen((prev) => !prev)}
        isMobileOpen={isMobileOpen}
        activeTab={activeTab}
        setActiveTab={setActiveTab}
      />

      <div className="flex-1 flex max-w-7xl w-full mx-auto">
        <Sidebar
          activeTab={activeTab}
          setActiveTab={setActiveTab}
          isMobileOpen={isMobileOpen}
          setIsMobileOpen={setIsMobileOpen}
        />

        <main className="flex-1 lg:pl-64 p-4 sm:p-6 lg:p-8 overflow-y-auto">
          {activeTab === 'scanner' && (
            <FoodScanner
              setActiveTab={setActiveTab}
              onSelectRecipe={handleSelectRecipe}
              onAskAssistant={handleAskAssistantAboutScan}
            />
          )}

          {activeTab === 'dashboard' && (
            <Dashboard setActiveTab={setActiveTab} onSelectRecipe={handleSelectRecipe} />
          )}

          {activeTab === 'explorer' && (
            <ProteinExplorer onSelectRecipe={handleSelectRecipe} setActiveTab={setActiveTab} />
          )}

          {activeTab === 'recipe_detail' && (
            <RecipeDetail
              recipeId={selectedRecipeId}
              onBack={() => setActiveTab('explorer')}
              setActiveTab={setActiveTab}
            />
          )}

          {activeTab === 'recommendations' && (
            <Recommendations onSelectRecipe={handleSelectRecipe} setActiveTab={setActiveTab} />
          )}

          {activeTab === 'diet_charts' && <DietChartPage />}

          {activeTab === 'scan_history' && (
            <ScanHistoryPage setActiveTab={setActiveTab} onAskAssistant={handleAskAssistantAboutScan} />
          )}

          {activeTab === 'meal_planner' && (
            <MealPlanner onSelectRecipe={handleSelectRecipe} setActiveTab={setActiveTab} />
          )}

          {activeTab === 'cost_comparison' && (
            <CostComparison onSelectRecipe={handleSelectRecipe} setActiveTab={setActiveTab} />
          )}

          {activeTab === 'shopping_list' && <ShoppingList />}

          {activeTab === 'saved_recipes' && (
            <SavedRecipes onSelectRecipe={handleSelectRecipe} setActiveTab={setActiveTab} />
          )}

          {activeTab === 'assistant' && <AIAssistant scanContextId={assistantScanContextId} />}

          {activeTab === 'profile' && <UserProfile />}

          {activeTab === 'admin' && user.role === 'admin' && <AdminDashboard />}
        </main>
      </div>
    </div>
  );
}
