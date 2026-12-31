import React, { useState } from 'react';
import { useAuth } from '../context/AuthContext';
import DhasaLogo from '../components/DhasaLogo';
import { Lock, Mail, User, ArrowRight, AlertCircle, Eye, EyeOff, ShieldCheck, PlayCircle } from 'lucide-react';

export default function AuthPage({ onReplayIntro }) {
  const { login, signup } = useAuth();
  const [mode, setMode] = useState('login'); // 'login' | 'signup' | 'admin'
  const [fullName, setFullName] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [showPassword, setShowPassword] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    setLoading(true);
    try {
      if (mode === 'login' || mode === 'admin') {
        await login(email.trim(), password);
      } else {
        if (fullName.trim().length < 2) {
          throw new Error('Please enter your full name (at least 2 characters).');
        }
        if (password.length < 6) {
          throw new Error('Password must be at least 6 characters.');
        }
        await signup({
          full_name: fullName.trim(),
          email: email.trim(),
          password,
        });
      }
    } catch (err) {
      setError(err.message || 'Authentication failed. Please try again.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-slate-950 text-white flex items-center justify-center p-4 sm:p-6">
      <div className="max-w-4xl w-full grid grid-cols-1 md:grid-cols-2 bg-slate-900 border border-slate-800 rounded-3xl overflow-hidden shadow-2xl">
        {/* Left Branding Panel with Official DHASA AI Logo */}
        <div className="p-6 sm:p-8 bg-gradient-to-br from-slate-950 via-slate-900 to-emerald-950/60 flex flex-col justify-between border-b md:border-b-0 md:border-r border-slate-800">
          <div className="space-y-5">
            <div className="bg-black rounded-2xl p-3 border border-slate-800 flex items-center justify-center">
              <DhasaLogo className="w-full max-w-[280px] h-auto" />
            </div>
            <div className="space-y-2">
              <h1 className="text-xl sm:text-2xl font-extrabold tracking-tight text-white">
                Global Food Scanner &amp; Nutrition AI
              </h1>
              <p className="text-xs sm:text-sm text-slate-300 leading-relaxed">
                Scan single or multi-food plates, search regional Tamil, Indian &amp; global foods, build balanced diet charts, and chat in Tamil, Tanglish, or English.
              </p>
            </div>
          </div>

          <div className="mt-6 pt-4 border-t border-slate-800/80 flex items-center justify-between gap-2 text-xs text-emerald-400 font-semibold">
            <span className="inline-flex items-center gap-2">
              <ShieldCheck className="w-4 h-4 shrink-0" />
              <span>Persistent cloud account access</span>
            </span>
            {onReplayIntro && (
              <button
                type="button"
                onClick={onReplayIntro}
                className="inline-flex items-center gap-1 text-slate-400 hover:text-white text-[11px] font-bold"
              >
                <PlayCircle className="w-3.5 h-3.5" />
                <span>Intro</span>
              </button>
            )}
          </div>
        </div>

        {/* Right Auth Form */}
        <div className="p-6 sm:p-8 flex flex-col justify-center space-y-6">
          {/* Mode Switch */}
          <div className="grid grid-cols-3 bg-slate-800/80 p-1 rounded-xl border border-slate-700 gap-1">
            <button
              type="button"
              onClick={() => {
                setMode('login');
                setError('');
              }}
              className={`py-2 rounded-lg text-xs font-bold transition-colors ${mode === 'login' ? 'bg-brand-500 text-white shadow' : 'text-slate-300 hover:text-white'
                }`}
            >
              Sign In
            </button>
            <button
              type="button"
              onClick={() => {
                setMode('signup');
                setError('');
              }}
              className={`py-2 rounded-lg text-xs font-bold transition-colors ${mode === 'signup' ? 'bg-brand-500 text-white shadow' : 'text-slate-300 hover:text-white'
                }`}
            >
              Create Account
            </button>
            <button
              type="button"
              onClick={() => {
                setMode('admin');
                setEmail('dharun07prasath@gmail.com');
                setError('');
              }}
              className={`py-2 rounded-lg text-xs font-bold transition-colors ${mode === 'admin' ? 'bg-amber-500 text-slate-950 shadow' : 'text-amber-300 hover:text-amber-200'
                }`}
            >
              Admin Login
            </button>
          </div>

          <div>
            <h2 className="text-xl font-extrabold text-white">
              {mode === 'admin'
                ? 'DHASA AI Admin Portal'
                : mode === 'login'
                ? 'Welcome back to DHASA AI'
                : 'Create your DHASA AI account'}
            </h2>
            <p className="text-xs text-slate-400 mt-1">
              {mode === 'admin'
                ? 'Authorized administrator access for dharun07prasath@gmail.com.'
                : mode === 'login'
                ? 'Sign in with your registered email address and password.'
                : 'Quick signup with your name, email address, and password.'}
            </p>
          </div>

          <form onSubmit={handleSubmit} className="space-y-4">
            {mode === 'signup' && (
              <div className="space-y-1.5">
                <label className="text-xs font-bold uppercase tracking-wider text-slate-400">
                  Full Name
                </label>
                <div className="relative">
                  <User className="w-4 h-4 text-slate-400 absolute left-3.5 top-1/2 -translate-y-1/2" />
                  <input
                    type="text"
                    required
                    value={fullName}
                    onChange={(e) => setFullName(e.target.value)}
                    placeholder="Enter your full name"
                    className="w-full pl-10 pr-4 py-2.5 rounded-xl bg-slate-800 border border-slate-700 text-sm text-white placeholder-slate-500 focus:outline-none focus:ring-2 focus:ring-brand-500"
                  />
                </div>
              </div>
            )}

            <div className="space-y-1.5">
              <label className="text-xs font-bold uppercase tracking-wider text-slate-400">
                Email Address
              </label>
              <div className="relative">
                <Mail className="w-4 h-4 text-slate-400 absolute left-3.5 top-1/2 -translate-y-1/2" />
                <input
                  type="email"
                  required
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="you@example.com"
                  className="w-full pl-10 pr-4 py-2.5 rounded-xl bg-slate-800 border border-slate-700 text-sm text-white placeholder-slate-500 focus:outline-none focus:ring-2 focus:ring-brand-500"
                />
              </div>
            </div>

            <div className="space-y-1.5">
              <label className="text-xs font-bold uppercase tracking-wider text-slate-400">
                Password
              </label>
              <div className="relative">
                <Lock className="w-4 h-4 text-slate-400 absolute left-3.5 top-1/2 -translate-y-1/2" />
                <input
                  type={showPassword ? 'text' : 'password'}
                  required
                  minLength={6}
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder="Minimum 6 characters"
                  className="w-full pl-10 pr-10 py-2.5 rounded-xl bg-slate-800 border border-slate-700 text-sm text-white placeholder-slate-500 focus:outline-none focus:ring-2 focus:ring-brand-500"
                />
                <button
                  type="button"
                  onClick={() => setShowPassword((prev) => !prev)}
                  className="absolute right-3 top-1/2 -translate-y-1/2 text-slate-400 hover:text-slate-200"
                  aria-label="Toggle password visibility"
                >
                  {showPassword ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
                </button>
              </div>
            </div>

            {error && (
              <div className="p-3 rounded-xl bg-red-950/60 border border-red-800 text-red-200 text-xs font-semibold flex items-start gap-2">
                <AlertCircle className="w-4 h-4 shrink-0 mt-0.5 text-red-400" />
                <span>{error}</span>
              </div>
            )}

            <button
              type="submit"
              disabled={loading}
              className="w-full py-3 rounded-xl bg-brand-500 hover:bg-brand-600 disabled:opacity-50 text-white font-bold text-sm flex items-center justify-center gap-2 shadow-lg shadow-brand-500/20 transition-colors"
            >
              <span>{loading ? 'Please wait...' : mode === 'login' ? 'Sign In' : 'Create Account'}</span>
              <ArrowRight className="w-4 h-4" />
            </button>
          </form>
        </div>
      </div>
    </div>
  );
}
