import React from 'react';
import { Globe } from 'lucide-react';
import { useAuth } from '../../hooks/AuthContext';
import { useI18n } from '../../i18n/I18nContext';
import { api } from '../../services/api';
import { cn } from '../../utils/cn';
import type { Language } from '../../types';

export function LanguageSelector({ className }: { className?: string }) {
  const { lang, setLang } = useI18n();
  const { user, updateLocalUser } = useAuth();

  const handleSelect = async (next: Language) => {
    setLang(next);
    if (user) {
      updateLocalUser({ preferred_language: next });
      try {
        await api.updatePreferences({ preferred_language: next });
      } catch {
        // local preference still persists immediately
      }
    }
  };

  return (
    <div
      className={cn(
        'inline-flex items-center rounded-lg border border-slate-200 bg-white p-0.5 shadow-sm',
        className
      )}
      role="group"
      aria-label="Language selector"
    >
      <span className="px-2 text-slate-400" aria-hidden="true">
        <Globe className="h-3.5 w-3.5" />
      </span>
      <button
        type="button"
        onClick={() => handleSelect('en')}
        className={cn(
          'rounded-md px-2.5 py-1 text-xs font-medium transition-colors',
          lang === 'en' ? 'bg-[#0F2942] text-white' : 'text-slate-600 hover:text-slate-900'
        )}
      >
        EN
      </button>
      <button
        type="button"
        onClick={() => handleSelect('hi')}
        className={cn(
          'rounded-md px-2.5 py-1 text-xs font-medium transition-colors',
          lang === 'hi' ? 'bg-[#0F2942] text-white' : 'text-slate-600 hover:text-slate-900'
        )}
      >
        हिन्दी
      </button>
    </div>
  );
}
