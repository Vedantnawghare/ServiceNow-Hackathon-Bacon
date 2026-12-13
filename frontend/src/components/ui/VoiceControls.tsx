import React from 'react';
import { Mic, MicOff, Volume2, VolumeX } from 'lucide-react';
import { useAuth } from '../../hooks/AuthContext';
import { useReadAloud, useVoiceInput } from '../../hooks/useVoiceInput';
import { useI18n } from '../../i18n/I18nContext';
import { cn } from '../../utils/cn';

interface VoiceFieldProps {
  value: string;
  onChange: (nextValue: string) => void;
  multiline?: boolean;
  rows?: number;
  placeholder?: string;
  id?: string;
  name?: string;
  ariaLabel?: string;
  className?: string;
  disabled?: boolean;
}

export function VoiceTextField({
  value,
  onChange,
  multiline = false,
  rows = 4,
  placeholder,
  id,
  name,
  ariaLabel,
  className,
  disabled,
}: VoiceFieldProps) {
  const { user } = useAuth();
  const { t } = useI18n();
  const voiceEnabled = user ? user.voice_input_enabled : true;

  const { isSupported, isListening, interimText, errorMessage, startListening, stopListening } =
    useVoiceInput((chunk) => {
      const prefix = value.trim().length > 0 ? value.trimEnd() + ' ' : '';
      onChange(prefix + chunk);
    });

  const sharedInputClass = cn(
    'w-full rounded-lg border border-slate-300 bg-white px-3.5 py-2.5 pr-12 text-sm text-slate-900 placeholder:text-slate-400 focus:border-teal-600 focus:outline-none focus:ring-2 focus:ring-teal-600/20 disabled:bg-slate-100',
    isListening && 'border-teal-600 ring-2 ring-teal-600/20',
    className
  );

  return (
    <div className="space-y-1.5">
      <div className="relative">
        {multiline ? (
          <textarea
            id={id}
            name={name}
            rows={rows}
            value={value}
            onChange={(e) => onChange(e.target.value)}
            placeholder={placeholder}
            aria-label={ariaLabel}
            disabled={disabled}
            className={sharedInputClass}
          />
        ) : (
          <input
            id={id}
            name={name}
            type="text"
            value={value}
            onChange={(e) => onChange(e.target.value)}
            placeholder={placeholder}
            aria-label={ariaLabel}
            disabled={disabled}
            className={cn(sharedInputClass, 'min-h-[42px]')}
          />
        )}

        {voiceEnabled && (
          <button
            type="button"
            onClick={isListening ? stopListening : startListening}
            title={isListening ? t.common.voiceStop : t.common.voiceSpeakInstead}
            aria-label={isListening ? t.common.voiceStop : t.common.voiceSpeakInstead}
            className={cn(
              'absolute right-2 top-2 inline-flex h-8 w-8 items-center justify-center rounded-md border transition-colors',
              isListening
                ? 'border-red-300 bg-red-50 text-red-700 animate-pulse'
                : 'border-slate-200 bg-slate-50 text-slate-600 hover:bg-teal-50 hover:text-teal-700 hover:border-teal-200'
            )}
          >
            {isListening ? <MicOff className="h-4 w-4" /> : <Mic className="h-4 w-4" />}
          </button>
        )}
      </div>

      {voiceEnabled && (isListening || interimText || errorMessage || !isSupported) && (
        <div className="flex flex-wrap items-center justify-between gap-2 text-xs">
          {isListening && (
            <span className="inline-flex items-center gap-1.5 font-medium text-teal-800">
              <span className="h-2 w-2 rounded-full bg-teal-600 animate-ping" />
              {t.common.voiceListening}
              {interimText ? ` — "${interimText}"` : ''}
            </span>
          )}
          {!isListening && errorMessage && (
            <span className="text-amber-800" role="status">
              {errorMessage}
            </span>
          )}
          {!isSupported && !errorMessage && (
            <span className="text-slate-500">{t.common.voiceUnsupported}</span>
          )}
          {isListening && (
            <button
              type="button"
              onClick={stopListening}
              className="text-xs font-medium text-red-700 underline hover:text-red-800"
            >
              {t.common.voiceStop}
            </button>
          )}
        </div>
      )}
    </div>
  );
}

export function ReadAloudButton({ text, className }: { text: string; className?: string }) {
  const { t } = useI18n();
  const { supported, isSpeaking, speak, stop } = useReadAloud();

  if (!supported) return null;

  return (
    <button
      type="button"
      onClick={() => (isSpeaking ? stop() : speak(text))}
      className={cn(
        'inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-white px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50',
        isSpeaking && 'border-teal-300 bg-teal-50 text-teal-800',
        className
      )}
    >
      {isSpeaking ? <VolumeX className="h-3.5 w-3.5" /> : <Volume2 className="h-3.5 w-3.5" />}
      {isSpeaking ? t.common.stopReading : t.common.readAloud}
    </button>
  );
}
