import React, { useEffect, useState } from 'react';
import { motion } from 'framer-motion';
import {
  BookOpen,
  CheckCircle2,
  Clock,
  HeartHandshake,
  Lock,
  MessageSquareHeart,
  ShieldCheck,
} from 'lucide-react';
import { Link, useNavigate } from 'react-router-dom';
import { Badge } from '../../components/ui/Badge';
import { Button } from '../../components/ui/Button';
import { Card, CardContent } from '../../components/ui/Card';
import { PageSkeleton } from '../../components/ui/Skeleton';
import { useToast } from '../../components/ui/ToastContext';
import { ReadAloudButton, VoiceTextField } from '../../components/ui/VoiceControls';
import { useI18n } from '../../i18n/I18nContext';
import { api } from '../../services/api';
import type { MirrorNotification } from '../../types';

export function MirrorPage() {
  const { lang, t } = useI18n();
  const { showToast } = useToast();
  const navigate = useNavigate();

  const [mirror, setMirror] = useState<MirrorNotification | null>(null);
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [reflectionNote, setReflectionNote] = useState('');

  useEffect(() => {
    api
      .getMirror()
      .then(setMirror)
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <PageSkeleton />;

  if (!mirror) {
    return (
      <Card>
        <CardContent className="p-8 sm:p-10 text-center space-y-4 max-w-xl mx-auto">
          <div className="mx-auto flex h-12 w-12 items-center justify-center rounded-full bg-emerald-50 text-emerald-700">
            <CheckCircle2 className="h-6 w-6" />
          </div>
          <h1 className="text-xl font-bold text-[#0F2942]">{t.mirror.noActiveTitle}</h1>
          <p className="text-sm text-slate-600">{t.mirror.noActiveDesc}</p>
          <div className="pt-2">
            <Link to="/student/support">
              <Button variant="primary">{t.mirror.openSupportAnyway}</Button>
            </Link>
          </div>
        </CardContent>
      </Card>
    );
  }

  const titleText = lang === 'hi' ? mirror.title_hi : mirror.title_en;
  const messageText = lang === 'hi' ? mirror.message_hi : mirror.message_en;

  const handleChoice = async (choice: 'talk_to_someone' | 'just_for_me' | 'not_now') => {
    setSubmitting(true);
    try {
      await api.respondToMirror(mirror.id, choice, reflectionNote || undefined);
      if (choice === 'talk_to_someone') {
        navigate('/student/support', {
          state: {
            mirrorNotificationId: mirror.id,
            prefillNote: reflectionNote,
          },
        });
      } else if (choice === 'just_for_me') {
        showToast(t.mirror.justForMeSuccess, 'info');
        navigate('/student/resources');
      } else {
        showToast(t.mirror.snoozeSuccess, 'info');
        setMirror(null);
      }
    } catch {
      showToast(t.common.errorGeneric, 'error');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <motion.div
      initial={{ opacity: 0, y: 8 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.25 }}
      className="mx-auto max-w-3xl space-y-6"
    >
      {/* Privacy Header */}
      <div className="flex flex-wrap items-center justify-between gap-3">
        <Badge tone="teal">
          <MessageSquareHeart className="h-3.5 w-3.5" />
          {t.mirror.badge}
        </Badge>
        <ReadAloudButton text={`${titleText}. ${messageText}`} />
      </div>

      {/* Main Warm Check-in Card */}
      <Card className="border-teal-200 shadow-md">
        <CardContent className="p-6 sm:p-8 space-y-6">
          <div className="space-y-2.5">
            <h1 className="text-2xl sm:text-3xl font-bold text-[#0F2942] leading-snug">{titleText}</h1>
            <p className="text-base text-slate-700 leading-relaxed">{messageText}</p>
          </div>

          {/* Factual Evidence */}
          {mirror.evidence.length > 0 && (
            <div className="rounded-xl border border-slate-200 bg-slate-50/80 p-4 sm:p-5 space-y-3">
              <p className="text-xs font-semibold uppercase tracking-wide text-slate-600">
                {t.mirror.evidenceTitle}
              </p>
              <div className="grid gap-2.5 sm:grid-cols-3">
                {mirror.evidence.map((item) => (
                  <div key={item.key} className="rounded-lg border border-slate-200 bg-white p-3.5">
                    <p className="text-xs font-medium text-slate-500">
                      {lang === 'hi' ? item.label_hi : item.label_en}
                    </p>
                    <p className="mt-1 text-sm font-semibold text-[#0F2942]">
                      {item.baseline_value} → {item.current_value}
                    </p>
                    <p className="mt-1 text-xs text-slate-600">
                      {lang === 'hi' ? item.description_hi : item.description_en}
                    </p>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* Optional Private Reflection with Voice Support */}
          <div className="space-y-1.5">
            <label htmlFor="mirror-reflection" className="block text-xs font-medium text-slate-600">
              {t.supportForm.whatHappenedLabel} (optional)
            </label>
            <VoiceTextField
              id="mirror-reflection"
              multiline
              rows={2}
              value={reflectionNote}
              onChange={setReflectionNote}
              placeholder={t.supportForm.whatHappenedPlaceholder}
            />
          </div>

          {/* Three Large, Clearly Distinguishable Choices */}
          <div className="space-y-3">
            <p className="text-sm font-semibold text-[#0F2942]">{t.mirror.choicesTitle}</p>

            <div className="grid gap-3">
              <button
                type="button"
                disabled={submitting}
                onClick={() => handleChoice('talk_to_someone')}
                className="group flex items-start gap-4 rounded-xl border-2 border-[#0F2942] bg-[#0F2942] p-5 text-left text-white transition-all hover:bg-[#1B4965] disabled:opacity-50"
              >
                <div className="rounded-lg bg-white/15 p-2.5">
                  <HeartHandshake className="h-6 w-6 text-teal-300" />
                </div>
                <div className="flex-1">
                  <p className="text-base font-bold">{t.mirror.talkTitle}</p>
                  <p className="mt-0.5 text-sm text-slate-200">{t.mirror.talkDesc}</p>
                </div>
              </button>

              <button
                type="button"
                disabled={submitting}
                onClick={() => handleChoice('just_for_me')}
                className="group flex items-start gap-4 rounded-xl border-2 border-teal-200 bg-teal-50/60 p-5 text-left transition-all hover:border-teal-400 hover:bg-teal-50 disabled:opacity-50"
              >
                <div className="rounded-lg bg-teal-100 p-2.5 text-teal-800">
                  <BookOpen className="h-6 w-6" />
                </div>
                <div className="flex-1">
                  <p className="text-base font-bold text-[#0F2942]">{t.mirror.justForMeTitle}</p>
                  <p className="mt-0.5 text-sm text-slate-700">{t.mirror.justForMeDesc}</p>
                </div>
              </button>

              <button
                type="button"
                disabled={submitting}
                onClick={() => handleChoice('not_now')}
                className="group flex items-start gap-4 rounded-xl border border-slate-300 bg-white p-5 text-left transition-all hover:border-slate-400 hover:bg-slate-50 disabled:opacity-50"
              >
                <div className="rounded-lg bg-slate-100 p-2.5 text-slate-700">
                  <Clock className="h-6 w-6" />
                </div>
                <div className="flex-1">
                  <p className="text-base font-bold text-slate-900">{t.mirror.notNowTitle}</p>
                  <p className="mt-0.5 text-sm text-slate-600">{t.mirror.notNowDesc}</p>
                </div>
              </button>
            </div>
          </div>

          {/* Non-escalation privacy guarantee */}
          <div className="flex items-start gap-2.5 rounded-lg border border-slate-200 bg-slate-50 px-4 py-3 text-xs text-slate-600">
            <Lock className="mt-0.5 h-4 w-4 shrink-0 text-teal-700" />
            <p>{t.mirror.privacyReassurance}</p>
          </div>
        </CardContent>
      </Card>
    </motion.div>
  );
}
