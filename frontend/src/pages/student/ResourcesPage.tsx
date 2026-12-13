import React, { useState } from 'react';
import { BookOpen, CheckCircle2, Lock, PhoneCall, Sparkles } from 'lucide-react';
import { Badge } from '../../components/ui/Badge';
import { Button } from '../../components/ui/Button';
import { Card, CardContent } from '../../components/ui/Card';
import { useI18n } from '../../i18n/I18nContext';

export function ResourcesPage() {
  const { t } = useI18n();
  const [expandedIndex, setExpandedIndex] = useState<number | null>(0);
  const [breathPhase, setBreathPhase] = useState<'idle' | 'inhale' | 'hold' | 'exhale'>('idle');

  const startBreathingDemo = () => {
    setBreathPhase('inhale');
    setTimeout(() => setBreathPhase('hold'), 3000);
    setTimeout(() => setBreathPhase('exhale'), 6000);
    setTimeout(() => setBreathPhase('idle'), 9500);
  };

  return (
    <div className="space-y-6">
      <div>
        <Badge tone="teal">
          <Lock className="h-3.5 w-3.5" />
          Private Self-Help Space
        </Badge>
        <h1 className="mt-2 text-2xl font-bold text-[#0F2942]">{t.resources.title}</h1>
        <p className="mt-1 text-sm text-slate-600 max-w-2xl">{t.resources.subtitle}</p>
      </div>

      <div className="grid gap-4 md:grid-cols-2">
        {t.resources.items.map((item, idx) => (
          <Card key={item.title} className="flex flex-col justify-between">
            <CardContent className="p-5 space-y-3">
              <div className="flex items-center justify-between">
                <span className="text-xs font-semibold uppercase tracking-wide text-teal-800">
                  {item.category}
                </span>
                <BookOpen className="h-4 w-4 text-slate-400" />
              </div>
              <h2 className="text-base font-bold text-[#0F2942]">{item.title}</h2>
              <p className="text-sm text-slate-600">{item.desc}</p>

              {expandedIndex === idx && (
                <div className="rounded-lg bg-slate-50 border border-slate-200 p-3.5 text-xs text-slate-700 space-y-2">
                  {idx === 0 && (
                    <ul className="space-y-1.5">
                      <li className="flex items-center gap-2">
                        <CheckCircle2 className="h-3.5 w-3.5 text-emerald-600" />
                        1. List only the next 2 highest-weight deliverables.
                      </li>
                      <li className="flex items-center gap-2">
                        <CheckCircle2 className="h-3.5 w-3.5 text-emerald-600" />
                        2. Work one 25-minute block on just the outline or starter file.
                      </li>
                      <li className="flex items-center gap-2">
                        <CheckCircle2 className="h-3.5 w-3.5 text-emerald-600" />
                        3. Message your course TA early if you need a short extension.
                      </li>
                    </ul>
                  )}
                  {idx === 2 && (
                    <div className="space-y-2">
                      <p>
                        Paced cycle: <strong>Inhale 4s → Hold 4s → Exhale 4s</strong>
                      </p>
                      <Button type="button" size="sm" variant="subtle" onClick={startBreathingDemo}>
                        <Sparkles className="h-3.5 w-3.5" />
                        {breathPhase === 'idle'
                          ? 'Start Guided Cycle'
                          : breathPhase === 'inhale'
                          ? 'Breathe in slowly...'
                          : breathPhase === 'hold'
                          ? 'Hold gently...'
                          : 'Breathe out slowly...'}
                      </Button>
                    </div>
                  )}
                  {(idx === 1 || idx === 3) && (
                    <p>
                      Academic Writing & Peer Tutoring Labs are open Monday–Friday, 10:00 AM to 6:00 PM in
                      Central Library Wing 2 and departmental study rooms.
                    </p>
                  )}
                </div>
              )}

              <Button
                type="button"
                variant="outline"
                size="sm"
                onClick={() => setExpandedIndex(expandedIndex === idx ? null : idx)}
              >
                {item.action}
              </Button>
            </CardContent>
          </Card>
        ))}
      </div>

      <Card className="border-teal-200 bg-teal-50/50">
        <CardContent className="p-5 flex items-start gap-3">
          <PhoneCall className="mt-0.5 h-5 w-5 shrink-0 text-teal-800" />
          <div>
            <h3 className="text-sm font-bold text-[#0F2942]">{t.resources.urgentBoxTitle}</h3>
            <p className="mt-1 text-sm text-slate-700">{t.resources.urgentBoxDesc}</p>
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
