import React from 'react';
import { ArrowLeft, CheckCircle2, Lock, ShieldCheck, XCircle } from 'lucide-react';
import { Link } from 'react-router-dom';
import { BeaconLogo } from '../../components/ui/BeaconLogo';
import { Card, CardContent } from '../../components/ui/Card';
import { LanguageSelector } from '../../components/ui/LanguageSelector';
import { useAuth } from '../../hooks/AuthContext';
import { useI18n } from '../../i18n/I18nContext';

export function PrivacyPage() {
  const { user } = useAuth();
  const { t } = useI18n();

  const backTo = user ? (user.role === 'counsellor' ? '/counsellor/dashboard' : '/student/dashboard') : '/login';

  return (
    <div className="min-h-screen bg-slate-50">
      <header className="border-b border-slate-200 bg-white">
        <div className="mx-auto flex h-16 max-w-5xl items-center justify-between px-4 sm:px-6">
          <BeaconLogo />
          <div className="flex items-center gap-3">
            <LanguageSelector />
            <Link to={backTo} className="inline-flex items-center gap-1.5 text-sm font-medium text-[#0F2942] hover:underline">
              <ArrowLeft className="h-4 w-4" />
              {t.common.back}
            </Link>
          </div>
        </div>
      </header>

      <main className="mx-auto max-w-4xl px-4 py-8 sm:px-6 space-y-6">
        <div className="space-y-2">
          <div className="inline-flex items-center gap-2 rounded-full bg-teal-50 border border-teal-200 px-3 py-1 text-xs font-medium text-teal-800">
            <ShieldCheck className="h-3.5 w-3.5" />
            Privacy-First Architecture
          </div>
          <h1 className="text-2xl sm:text-3xl font-bold text-[#0F2942]">
            BEACON Privacy, Consent & Ethical AI Charter
          </h1>
          <p className="text-sm text-slate-600">
            BEACON is built on strict data minimisation, student agency, and explainable support — never surveillance or automated clinical diagnosis.
          </p>
        </div>

        <div className="grid gap-5 md:grid-cols-2">
          <Card>
            <CardContent className="p-5 space-y-3">
              <h2 className="flex items-center gap-2 text-base font-semibold text-[#0F2942]">
                <CheckCircle2 className="h-5 w-5 text-emerald-600" />
                Permitted Academic Engagement Signals
              </h2>
              <ul className="space-y-2 text-sm text-slate-700 list-disc pl-5">
                <li>Course attendance records</li>
                <li>Assignment submission timing & completion</li>
                <li>Learning Management System (LMS) weekly engagement</li>
                <li>Voluntary student Mirror check-in responses</li>
                <li>Student-initiated support requests & approved summaries</li>
              </ul>
            </CardContent>
          </Card>

          <Card>
            <CardContent className="p-5 space-y-3">
              <h2 className="flex items-center gap-2 text-base font-semibold text-[#0F2942]">
                <XCircle className="h-5 w-5 text-red-600" />
                {t.settings.neverUsedTitle}
              </h2>
              <ul className="space-y-2 text-sm text-slate-700">
                {t.settings.neverUsedList.map((item) => (
                  <li key={item} className="flex items-start gap-2">
                    <span className="mt-1.5 h-1.5 w-1.5 shrink-0 rounded-full bg-red-500" />
                    <span>{item}</span>
                  </li>
                ))}
              </ul>
            </CardContent>
          </Card>
        </div>

        <Card>
          <CardContent className="p-5 space-y-3">
            <h2 className="flex items-center gap-2 text-base font-semibold text-[#0F2942]">
              <Lock className="h-5 w-5 text-teal-700" />
              Core Student Safeguards
            </h2>
            <div className="grid gap-3 sm:grid-cols-2 text-sm text-slate-700">
              <div className="rounded-lg bg-slate-50 p-3.5 border border-slate-200">
                <p className="font-semibold text-slate-900">Personalised Baseline</p>
                <p className="mt-1 text-xs text-slate-600">
                  Your recent routine is compared only against your own historical pattern, never ranked against peers.
                </p>
              </div>
              <div className="rounded-lg bg-slate-50 p-3.5 border border-slate-200">
                <p className="font-semibold text-slate-900">No Penalty for Silence</p>
                <p className="mt-1 text-xs text-slate-600">
                  Choosing &ldquo;Not Now&rdquo; or &ldquo;Just For Me&rdquo; on Mirror never notifies staff or escalates risk levels.
                </p>
              </div>
              <div className="rounded-lg bg-slate-50 p-3.5 border border-slate-200">
                <p className="font-semibold text-slate-900">Explicit Consent Gate</p>
                <p className="mt-1 text-xs text-slate-600">
                  Wellbeing advisers only see baseline comparisons or Mirror signals if you explicitly toggle them on before submitting.
                </p>
              </div>
              <div className="rounded-lg bg-slate-50 p-3.5 border border-slate-200">
                <p className="font-semibold text-slate-900">Role-Isolated Counselling Notes</p>
                <p className="mt-1 text-xs text-slate-600">
                  Adviser notes are stored separately and restricted strictly to the assigned adviser.
                </p>
              </div>
            </div>
          </CardContent>
        </Card>
      </main>
    </div>
  );
}
