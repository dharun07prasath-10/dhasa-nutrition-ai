import React, { useEffect, useState } from 'react';
import DhasaLogo from './DhasaLogo';
import { SkipForward } from 'lucide-react';

export default function IntroAnimation({ onComplete }) {
  // Phases:
  // 0: Dark cinematic background + lighting
  // 1: Logo reveal (centered fade-in + scale + glow)
  // 2: Brief stationary pause on logo
  // 3: Reveal "Created by"
  // 4: Reveal "Dharun Prasath"
  // 5: Reveal tagline
  // 6: Smooth fade-out transition to login
  const [phase, setPhase] = useState(0);

  useEffect(() => {
    const timers = [
      setTimeout(() => setPhase(1), 350),
      setTimeout(() => setPhase(2), 1300),
      setTimeout(() => setPhase(3), 1950),
      setTimeout(() => setPhase(4), 2450),
      setTimeout(() => setPhase(5), 3150),
      setTimeout(() => setPhase(6), 4700),
      setTimeout(() => onComplete(), 5250),
    ];
    return () => timers.forEach(clearTimeout);
  }, [onComplete]);

  return (
    <div
      className={`fixed inset-0 z-50 bg-[#04070d] text-white flex flex-col items-center justify-center px-6 overflow-hidden transition-opacity duration-500 ${
        phase === 6 ? 'opacity-0 pointer-events-none' : 'opacity-100'
      }`}
    >
      {/* Subtle cinematic ambient lighting */}
      <div className="pointer-events-none absolute inset-0 overflow-hidden">
        <div className="animate-dhasa-aura absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 w-[360px] sm:w-[560px] h-[360px] sm:h-[560px] rounded-full bg-emerald-500/15 blur-[110px]" />
        <div className="absolute -top-24 -left-24 w-72 h-72 rounded-full bg-teal-500/10 blur-[100px]" />
        <div className="absolute -bottom-24 -right-24 w-72 h-72 rounded-full bg-emerald-600/10 blur-[100px]" />
      </div>

      {/* Skip Intro Button */}
      <button
        type="button"
        onClick={onComplete}
        className="absolute top-5 right-5 sm:top-7 sm:right-7 z-20 px-3.5 py-2 rounded-full bg-white/10 hover:bg-white/20 border border-white/15 text-xs font-bold text-slate-200 inline-flex items-center gap-1.5 backdrop-blur-md transition-colors"
      >
        <span>Skip Intro</span>
        <SkipForward className="w-3.5 h-3.5" />
      </button>

      {/* Center Stage */}
      <div className="relative z-10 flex flex-col items-center text-center max-w-xl w-full">
        {/* Step 2 & 3: Original DHASA AI Logo Reveal & Stationary Hold */}
        <div
          className={`relative rounded-3xl p-2.5 sm:p-3 bg-black/90 border border-emerald-500/30 shadow-2xl ${
            phase >= 1 ? 'animate-dhasa-logo' : 'opacity-0 scale-90'
          }`}
        >
          <DhasaLogo
            className="w-56 sm:w-72 md:w-80 h-auto"
            alt="DHASA AI Official Logo"
          />
        </div>

        {/* Step 4: Creator Name strictly BELOW the stationary logo, revealed after logo settles */}
        <div className="mt-7 min-h-[58px] flex flex-col items-center justify-start space-y-1">
          {phase >= 3 && (
            <p className="animate-dhasa-fade-up text-xs sm:text-sm uppercase tracking-[0.26em] text-slate-400 font-semibold">
              Created by
            </p>
          )}
          {phase >= 4 && (
            <p className="animate-dhasa-fade-up text-lg sm:text-2xl font-extrabold tracking-wide bg-gradient-to-r from-emerald-300 via-white to-teal-300 bg-clip-text text-transparent">
              Dharun Prasath
            </p>
          )}
        </div>

        {/* Step 5: Tagline */}
        <div className="mt-5 min-h-[54px] flex flex-col items-center justify-start space-y-1">
          {phase >= 5 && (
            <div className="animate-dhasa-fade-up space-y-1">
              <p className="text-sm sm:text-base font-bold text-emerald-400 tracking-wide">
                Smart Food. Smart Nutrition.
              </p>
              <p className="text-xs sm:text-sm text-slate-400 font-medium">
                Your AI-Powered Food &amp; Nutrition Assistant
              </p>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
