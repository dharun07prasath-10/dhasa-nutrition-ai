import React from 'react';
import { useAuth } from '../context/AuthContext';
import {
  LayoutDashboard,
  Camera,
  Search,
  Bot,
  ClipboardList,
  History,
  Settings,
  LogOut,
  ShieldCheck,
  Sparkles,
  CalendarDays,
  Scale,
  ShoppingCart,
  Bookmark,
  ChefHat,
  User,
} from 'lucide-react';

export default function Sidebar({ activeTab, setActiveTab, isMobileOpen, setIsMobileOpen }) {
  const { user, logout } = useAuth();

  const navSections = [
    {
      title: 'DHASA AI Core',
      items: [
        { id: 'dashboard', label: 'Dashboard', icon: LayoutDashboard },
        { id: 'scanner', label: 'AI Food Scanner', icon: Camera, badge: 'Vision' },
        { id: 'explorer', label: 'Global Food Search', icon: Search, badge: 'Global' },
        { id: 'assistant', label: 'DHASA AI Assistant', icon: Bot, badge: 'TA/EN' },
        { id: 'diet_charts', label: 'AI Diet Chart Generator', icon: ClipboardList },
      ],
    },
    {
      title: 'My Saved Data',
      items: [
        { id: 'scan_history', label: 'Scan History', icon: History },
        { id: 'recommendations', label: 'Protein Suggestions', icon: Sparkles },
        { id: 'saved_recipes', label: 'Saved Recipes', icon: Bookmark },
        { id: 'meal_planner', label: '7-Day Meal Planner', icon: CalendarDays },
        { id: 'cost_comparison', label: 'Protein & Cost Matrix', icon: Scale },
        { id: 'shopping_list', label: 'Shopping List', icon: ShoppingCart },
        { id: 'recipe_detail', label: 'Nutrition & Recipe Info', icon: ChefHat },
      ],
    },
    {
      title: 'Account',
      items: [
        { id: 'profile', label: 'Profile & Settings', icon: Settings },
      ],
    },
  ];

  if (user?.role === 'admin') {
    navSections.unshift({
      title: 'Administration',
      items: [{ id: 'admin', label: 'Admin Dashboard', icon: ShieldCheck, badge: 'Admin' }],
    });
  }

  const handleSelect = (id) => {
    setActiveTab(id);
    if (setIsMobileOpen) setIsMobileOpen(false);
  };

  return (
    <>
      {isMobileOpen && (
        <div
          onClick={() => setIsMobileOpen(false)}
          className="fixed inset-0 bg-slate-950/60 backdrop-blur-sm z-40 lg:hidden"
        />
      )}

      <aside
        className={`fixed top-16 bottom-0 left-0 w-64 bg-white dark:bg-slate-900 border-r border-slate-200 dark:border-slate-800 z-40 overflow-y-auto transition-transform duration-300 lg:translate-x-0 ${
          isMobileOpen ? 'translate-x-0' : '-translate-x-full'
        }`}
      >
        <div className="p-4 space-y-5">
          {/* Compact User Badge */}
          <div className="p-3 rounded-2xl bg-slate-50 dark:bg-slate-800/60 border border-slate-200 dark:border-slate-800 flex items-center gap-2.5">
            <div className="w-8 h-8 rounded-xl bg-brand-500 text-white flex items-center justify-center text-xs font-extrabold shrink-0">
              <User className="w-4 h-4" />
            </div>
            <div className="min-w-0">
              <p className="text-xs font-bold text-slate-900 dark:text-white truncate">{user?.full_name}</p>
              <p className="text-[11px] text-slate-500 truncate">{user?.email}</p>
            </div>
          </div>

          {navSections.map((section, sIdx) => (
            <div key={sIdx} className="space-y-1">
              <h3 className="text-[11px] font-bold uppercase tracking-wider text-slate-400 dark:text-slate-500 px-3">
                {section.title}
              </h3>
              <div className="space-y-1">
                {section.items.map((item) => {
                  const Icon = item.icon;
                  const isActive = activeTab === item.id;
                  return (
                    <button
                      key={item.id}
                      onClick={() => handleSelect(item.id)}
                      className={`w-full flex items-center justify-between px-3 py-2 rounded-xl text-xs font-bold transition-colors ${
                        isActive
                          ? 'bg-brand-500 text-white shadow-sm'
                          : 'text-slate-600 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-slate-800/60'
                      }`}
                    >
                      <div className="flex items-center gap-2.5 min-w-0">
                        <Icon className={`w-4 h-4 shrink-0 ${isActive ? 'text-white' : 'text-slate-500 dark:text-slate-400'}`} />
                        <span className="truncate">{item.label}</span>
                      </div>
                      {item.badge && (
                        <span
                          className={`text-[10px] px-2 py-0.5 rounded-full font-extrabold shrink-0 ${
                            isActive
                              ? 'bg-white/20 text-white'
                              : 'bg-brand-100 dark:bg-brand-950/80 text-brand-700 dark:text-brand-300 border border-brand-200 dark:border-brand-800/60'
                          }`}
                        >
                          {item.badge}
                        </span>
                      )}
                    </button>
                  );
                })}
              </div>
            </div>
          ))}

          {/* Logout Action */}
          <div className="pt-2 border-t border-slate-200 dark:border-slate-800">
            <button
              onClick={logout}
              className="w-full flex items-center gap-2.5 px-3 py-2.5 rounded-xl text-xs font-bold text-red-600 dark:text-red-400 hover:bg-red-50 dark:hover:bg-red-950/40 transition-colors"
            >
              <LogOut className="w-4 h-4" />
              <span>Logout</span>
            </button>
          </div>
        </div>
      </aside>
    </>
  );
}
