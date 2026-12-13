import React, { useEffect, useState } from 'react';
import { zodResolver } from '@hookform/resolvers/zod';
import { AlertTriangle, ArrowLeft, CheckCircle2, HeartHandshake, ShieldCheck } from 'lucide-react';
import { Controller, useForm } from 'react-hook-form';
import { useLocation, useNavigate } from 'react-router-dom';
import { z } from 'zod';
import { Badge } from '../../components/ui/Badge';
import { Button } from '../../components/ui/Button';
import { Card, CardContent, CardHeader } from '../../components/ui/Card';
import { useToast } from '../../components/ui/ToastContext';
import { ReadAloudButton, VoiceTextField } from '../../components/ui/VoiceControls';
import { useI18n } from '../../i18n/I18nContext';
import { api, ApiError } from '../../services/api';

const supportSchema = z.object({
  category: z.enum([
    'academic_pressure',
    'university_adjustment',
    'personal_circumstances',
    'social_campus_adjustment',
    'study_difficulties',
    'other',
    'prefer_not_to_disclose',
  ]),
  what_happened: z.string().min(5, 'Please share a brief note (at least 5 characters).'),
  preferred_support_type: z.string().min(2, 'Please tell us what support feels most helpful.'),
  preferred_contact_method: z.enum([
    'university_email',
    'video_session',
    'in_person',
    'phone_call',
    'secure_message',
  ]),
  availability: z.string().min(2, 'Please share when you are generally available.'),
  share_engagement_summary: z.boolean(),
  share_baseline_comparison: z.boolean(),
  share_explainable_signals: z.boolean(),
  urgent_attention_requested: z.boolean(),
  student_approved_summary: z.string().min(5),
  consent_confirmed: z.boolean().refine((v) => v === true, {
    message: 'Please explicitly confirm your consent before submitting.',
  }),
});

type SupportFormValues = z.infer<typeof supportSchema>;

export function SupportRequestPage() {
  const { t } = useI18n();
  const { showToast } = useToast();
  const navigate = useNavigate();
  const location = useLocation();
  const locState = (location.state as { mirrorNotificationId?: number; prefillNote?: string } | null) || null;

  const [step, setStep] = useState<'compose' | 'review'>('compose');
  const [submitting, setSubmitting] = useState(false);

  const {
    control,
    watch,
    setValue,
    trigger,
    handleSubmit,
    formState: { errors },
  } = useForm<SupportFormValues>({
    resolver: zodResolver(supportSchema),
    defaultValues: {
      category: 'academic_pressure',
      what_happened: locState?.prefillNote || '',
      preferred_support_type: '1-on-1 wellbeing adviser conversation',
      preferred_contact_method: 'university_email',
      availability: 'Weekdays after 2:00 PM',
      share_engagement_summary: true,
      share_baseline_comparison: false,
      share_explainable_signals: false,
      urgent_attention_requested: false,
      student_approved_summary: locState?.prefillNote || '',
      consent_confirmed: false,
    },
  });

  // Load default consent settings
  useEffect(() => {
    api
      .getConsent()
      .then((c) => {
        setValue('share_baseline_comparison', c.share_baseline_with_adviser);
        setValue('share_explainable_signals', c.share_signals_with_adviser);
      })
      .catch(() => {});
  }, [setValue]);

  const whatHappened = watch('what_happened');
  const category = watch('category');
  const contactMethod = watch('preferred_contact_method');
  const availability = watch('availability');
  const shareEngagement = watch('share_engagement_summary');
  const shareBaseline = watch('share_baseline_comparison');
  const shareSignals = watch('share_explainable_signals');

  const goToReview = async () => {
    const valid = await trigger([
      'category',
      'what_happened',
      'preferred_support_type',
      'preferred_contact_method',
      'availability',
    ]);
    if (!valid) return;
    if (!watch('student_approved_summary').trim() || watch('student_approved_summary') === locState?.prefillNote) {
      setValue('student_approved_summary', whatHappened);
    }
    setStep('review');
    window.scrollTo({ top: 0, behavior: 'smooth' });
  };

  const onSubmit = async (values: SupportFormValues) => {
    setSubmitting(true);
    try {
      const created = await api.createSupportRequest({
        ...values,
        mirror_notification_id: locState?.mirrorNotificationId ?? null,
      });
      showToast(`Support request ${created.case_number} submitted cleanly.`, 'success');
      navigate(`/student/cases/${created.id}`);
    } catch (err) {
      showToast(err instanceof ApiError ? err.message : t.common.errorGeneric, 'error');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="mx-auto max-w-3xl space-y-6">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <Badge tone="teal">
            <HeartHandshake className="h-3.5 w-3.5" />
            {step === 'compose' ? 'Step 1 of 2' : 'Step 2 of 2 — Consent & Review'}
          </Badge>
          <h1 className="mt-2 text-2xl font-bold text-[#0F2942]">{t.supportForm.title}</h1>
          <p className="mt-1 text-sm text-slate-600">{t.supportForm.subtitle}</p>
        </div>
        <ReadAloudButton text={`${t.supportForm.title}. ${t.supportForm.subtitle}`} />
      </div>

      <form onSubmit={handleSubmit(onSubmit)} className="space-y-5">
        {step === 'compose' ? (
          <Card>
            <CardContent className="p-6 space-y-5">
              {/* 1. Category & What Happened */}
              <div className="space-y-3">
                <h2 className="text-base font-semibold text-[#0F2942]">{t.supportForm.step1}</h2>
                <div>
                  <label htmlFor="category" className="block text-sm font-medium text-slate-800 mb-1.5">
                    {t.supportForm.categoryLabel}
                  </label>
                  <Controller
                    name="category"
                    control={control}
                    render={({ field }) => (
                      <select
                        id="category"
                        {...field}
                        className="w-full min-h-[44px] rounded-lg border border-slate-300 bg-white px-3.5 py-2 text-sm text-slate-900 focus:border-teal-600 focus:outline-none focus:ring-2 focus:ring-teal-600/20"
                      >
                        {Object.entries(t.supportForm.categories).map(([key, label]) => (
                          <option key={key} value={key}>
                            {label}
                          </option>
                        ))}
                      </select>
                    )}
                  />
                </div>

                <div>
                  <label htmlFor="what_happened" className="block text-sm font-medium text-slate-800 mb-1.5">
                    {t.supportForm.whatHappenedLabel}
                  </label>
                  <Controller
                    name="what_happened"
                    control={control}
                    render={({ field }) => (
                      <VoiceTextField
                        id="what_happened"
                        multiline
                        rows={4}
                        value={field.value}
                        onChange={field.onChange}
                        placeholder={t.supportForm.whatHappenedPlaceholder}
                      />
                    )}
                  />
                  {errors.what_happened && (
                    <p className="mt-1 text-xs text-red-700">{errors.what_happened.message}</p>
                  )}
                </div>
              </div>

              {/* 2. Support Type */}
              <div>
                <label htmlFor="preferred_support_type" className="block text-sm font-medium text-slate-800 mb-1.5">
                  {t.supportForm.supportTypeLabel}
                </label>
                <Controller
                  name="preferred_support_type"
                  control={control}
                  render={({ field }) => (
                    <VoiceTextField
                      id="preferred_support_type"
                      value={field.value}
                      onChange={field.onChange}
                      placeholder={t.supportForm.supportTypePlaceholder}
                    />
                  )}
                />
                {errors.preferred_support_type && (
                  <p className="mt-1 text-xs text-red-700">{errors.preferred_support_type.message}</p>
                )}
              </div>

              {/* 3 & 4. Contact method and availability */}
              <div className="grid gap-4 sm:grid-cols-2">
                <div>
                  <label htmlFor="contact_method" className="block text-sm font-medium text-slate-800 mb-1.5">
                    {t.supportForm.contactMethodLabel}
                  </label>
                  <Controller
                    name="preferred_contact_method"
                    control={control}
                    render={({ field }) => (
                      <select
                        id="contact_method"
                        {...field}
                        className="w-full min-h-[44px] rounded-lg border border-slate-300 bg-white px-3.5 py-2 text-sm text-slate-900 focus:border-teal-600 focus:outline-none focus:ring-2 focus:ring-teal-600/20"
                      >
                        {Object.entries(t.supportForm.contactMethods).map(([key, label]) => (
                          <option key={key} value={key}>
                            {label}
                          </option>
                        ))}
                      </select>
                    )}
                  />
                </div>

                <div>
                  <label htmlFor="availability" className="block text-sm font-medium text-slate-800 mb-1.5">
                    {t.supportForm.availabilityLabel}
                  </label>
                  <Controller
                    name="availability"
                    control={control}
                    render={({ field }) => (
                      <VoiceTextField
                        id="availability"
                        value={field.value}
                        onChange={field.onChange}
                        placeholder={t.supportForm.availabilityPlaceholder}
                      />
                    )}
                  />
                  {errors.availability && (
                    <p className="mt-1 text-xs text-red-700">{errors.availability.message}</p>
                  )}
                </div>
              </div>

              {/* Urgent human attention toggle */}
              <div className="rounded-xl border border-amber-200 bg-amber-50/60 p-4 space-y-2">
                <Controller
                  name="urgent_attention_requested"
                  control={control}
                  render={({ field }) => (
                    <label className="flex items-start gap-3 cursor-pointer">
                      <input
                        type="checkbox"
                        checked={field.value}
                        onChange={(e) => field.onChange(e.target.checked)}
                        className="mt-1 h-4 w-4 rounded border-amber-400 text-amber-700 focus:ring-amber-600"
                      />
                      <span className="text-sm font-medium text-amber-950">{t.supportForm.urgentLabel}</span>
                    </label>
                  )}
                />
                <p className="pl-7 text-xs text-amber-900 flex items-start gap-1.5">
                  <AlertTriangle className="h-3.5 w-3.5 shrink-0 mt-0.5" />
                  {t.supportForm.urgentNote}
                </p>
              </div>

              {/* 5. Sharing Consent Controls */}
              <div className="rounded-xl border border-slate-200 bg-slate-50 p-4 sm:p-5 space-y-3">
                <h3 className="text-sm font-semibold text-[#0F2942]">{t.supportForm.consentSectionTitle}</h3>
                <p className="text-xs text-slate-600">{t.supportForm.consentSectionDesc}</p>

                <div className="space-y-2.5 text-sm text-slate-800">
                  <Controller
                    name="share_engagement_summary"
                    control={control}
                    render={({ field }) => (
                      <label className="flex items-center gap-3 cursor-pointer">
                        <input
                          type="checkbox"
                          checked={field.value}
                          onChange={(e) => field.onChange(e.target.checked)}
                          className="h-4 w-4 rounded border-slate-300 text-teal-700"
                        />
                        <span>{t.supportForm.shareEngagement}</span>
                      </label>
                    )}
                  />
                  <Controller
                    name="share_baseline_comparison"
                    control={control}
                    render={({ field }) => (
                      <label className="flex items-center gap-3 cursor-pointer">
                        <input
                          type="checkbox"
                          checked={field.value}
                          onChange={(e) => field.onChange(e.target.checked)}
                          className="h-4 w-4 rounded border-slate-300 text-teal-700"
                        />
                        <span>{t.supportForm.shareBaseline}</span>
                      </label>
                    )}
                  />
                  <Controller
                    name="share_explainable_signals"
                    control={control}
                    render={({ field }) => (
                      <label className="flex items-center gap-3 cursor-pointer">
                        <input
                          type="checkbox"
                          checked={field.value}
                          onChange={(e) => field.onChange(e.target.checked)}
                          className="h-4 w-4 rounded border-slate-300 text-teal-700"
                        />
                        <span>{t.supportForm.shareSignals}</span>
                      </label>
                    )}
                  />
                </div>
              </div>

              <div className="flex justify-end pt-2">
                <Button type="button" size="lg" onClick={goToReview}>
                  {t.common.review}
                </Button>
              </div>
            </CardContent>
          </Card>
        ) : (
          <Card className="border-teal-200">
            <CardHeader>
              <div className="flex items-center gap-2">
                <ShieldCheck className="h-5 w-5 text-teal-700" />
                <h2 className="text-base font-semibold text-[#0F2942]">{t.supportForm.summaryPreviewTitle}</h2>
              </div>
            </CardHeader>
            <CardContent className="p-6 space-y-5">
              <div className="grid gap-3 sm:grid-cols-3 rounded-lg bg-slate-50 border border-slate-200 p-4 text-xs">
                <div>
                  <span className="text-slate-500 block">Category</span>
                  <span className="font-semibold text-slate-900">{t.supportForm.categories[category]}</span>
                </div>
                <div>
                  <span className="text-slate-500 block">Contact Preference</span>
                  <span className="font-semibold text-slate-900">
                    {t.supportForm.contactMethods[contactMethod]}
                  </span>
                </div>
                <div>
                  <span className="text-slate-500 block">Availability</span>
                  <span className="font-semibold text-slate-900">{availability}</span>
                </div>
              </div>

              <div>
                <label htmlFor="approved_summary" className="block text-sm font-medium text-slate-800 mb-1.5">
                  {t.supportForm.approvedSummaryLabel}
                </label>
                <Controller
                  name="student_approved_summary"
                  control={control}
                  render={({ field }) => (
                    <VoiceTextField
                      id="approved_summary"
                      multiline
                      rows={4}
                      value={field.value}
                      onChange={field.onChange}
                    />
                  )}
                />
              </div>

              <div className="rounded-lg border border-slate-200 p-4 space-y-2 text-xs text-slate-700">
                <p className="font-semibold text-slate-900">Data visibility summary for assigned adviser:</p>
                <p>• Engagement summary: <strong>{shareEngagement ? 'Shared' : 'Private (Not shared)'}</strong></p>
                <p>• Personal baseline comparison: <strong>{shareBaseline ? 'Shared' : 'Private (Not shared)'}</strong></p>
                <p>• Explainable Mirror indicators: <strong>{shareSignals ? 'Shared' : 'Private (Not shared)'}</strong></p>
              </div>

              <div className="rounded-xl border-2 border-teal-200 bg-teal-50/50 p-4">
                <Controller
                  name="consent_confirmed"
                  control={control}
                  render={({ field }) => (
                    <label className="flex items-start gap-3 cursor-pointer">
                      <input
                        type="checkbox"
                        checked={field.value}
                        onChange={(e) => field.onChange(e.target.checked)}
                        className="mt-1 h-4 w-4 rounded border-teal-500 text-teal-700 focus:ring-teal-600"
                      />
                      <span className="text-sm font-medium text-[#0F2942]">{t.supportForm.confirmCheckbox}</span>
                    </label>
                  )}
                />
                {errors.consent_confirmed && (
                  <p className="mt-2 pl-7 text-xs font-medium text-red-700">
                    {errors.consent_confirmed.message}
                  </p>
                )}
              </div>

              <div className="flex flex-wrap items-center justify-between gap-3 pt-2">
                <Button type="button" variant="outline" onClick={() => setStep('compose')}>
                  <ArrowLeft className="h-4 w-4" />
                  {t.common.back}
                </Button>
                <Button type="submit" variant="secondary" size="lg" disabled={submitting}>
                  <CheckCircle2 className="h-4 w-4" />
                  {submitting ? t.supportForm.submitting : t.supportForm.submitBtn}
                </Button>
              </div>
            </CardContent>
          </Card>
        )}
      </form>
    </div>
  );
}
