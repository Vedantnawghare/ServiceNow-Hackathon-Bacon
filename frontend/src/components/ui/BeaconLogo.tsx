import React from 'react';
import { cn } from '../../utils/cn';

export function BeaconLogo({ className, compact = false }: { className?: string; compact?: boolean }) {
  return (
    <div className={cn('flex items-center gap-2.5 select-none', className)}>
      <div className="relative flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-[#0F2942] text-white shadow-sm">
        <svg viewBox="0 0 24 24" className="h-5 w-5" fill="none" stroke="currentColor" strokeWidth="2">
          <path d="M12 3v3" strokeLinecap="round" stroke="#5EEAD4" />
          <path d="M6.5 7.5L8.5 9.5" strokeLinecap="round" stroke="#5EEAD4" />
          <path d="M17.5 7.5L15.5 9.5" strokeLinecap="round" stroke="#5EEAD4" />
          <path d="M9 12a3 3 0 0 1 6 0v7H9v-7Z" fill="white" fillOpacity="0.15" stroke="white" />
          <path d="M7 20h10" strokeLinecap="round" />
        </svg>
      </div>
      {!compact && (
        <div className="leading-tight">
          <span className="block text-base font-bold tracking-tight text-[#0F2942]">BEACON</span>
          <span className="block text-[11px] font-medium text-slate-500">Wellbeing Early Support</span>
        </div>
      )}
    </div>
  );
}
