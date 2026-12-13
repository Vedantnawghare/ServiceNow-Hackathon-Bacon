import React from 'react';
import { ArrowLeft, Compass, HeartHandshake, Layers, Sparkles } from 'lucide-react';
import { Link } from 'react-router-dom';
import { BeaconLogo } from '../../components/ui/BeaconLogo';
import { Card, CardContent } from '../../components/ui/Card';
import { LanguageSelector } from '../../components/ui/LanguageSelector';
import { useI18n } from '../../i18n/I18nContext';

export function AboutPage() {
  const { t } = useI18n();

  return (
    <div className="min-h-screen bg-slate-50">
      <header className="border-b border-slate-200 bg-white">
        <div className="mx-auto flex h-16 max-w-5xl items-center justify-between px-4 sm:px-6">
          <BeaconLogo />
          <div className="flex items-center gap-3">
            <LanguageSelector />
            <Link to="/login" className="inline-flex items-center gap-1.5 text-sm font-medium text-[#0F2942] hover:underline">
              <ArrowLeft className="h-4 w-4" />
              {t.common.loginLink}
            </Link>
          </div>
        </div>
      </header>

      <main className="mx-auto max-w-4xl px-4 py-8 sm:px-6 space-y-6">
        <div className="space-y-2">
          <h1 className="text-2xl sm:text-3xl font-bold text-[#0F2942]">About BEACON</h1>
          <p className="text-base text-teal-800 font-medium">{t.brand.tagline}</p>
          <p className="text-sm text-slate-600 leading-relaxed">
            Built for Track 02 (Early Warning System), BEACON addresses rising student wellbeing demand across distributed
            university departments by spotting gentle changes early, explaining them transparently, and routing consented
            support requests into ServiceNow without 3-week silent wait times.
          </p>
        </div>

        <div className="grid gap-4 sm:grid-cols-2">
          <Card>
            <CardContent className="p-5 space-y-2">
              <Sparkles className="h-5 w-5 text-teal-700" />
              <h2 className="font-semibold text-[#0F2942]">1. Personalised Baseline & Explainability</h2>
              <p className="text-sm text-slate-600">
                Uses rolling historical statistics and explainable indicators tailored to each student&apos;s own routine.
              </p>
            </CardContent>
          </Card>
          <Card>
            <CardContent className="p-5 space-y-2">
              <Compass className="h-5 w-5 text-teal-700" />
              <h2 className="font-semibold text-[#0F2942]">2. Private Mirror Check-in</h2>
              <p className="text-sm text-slate-600">
                Respects student autonomy with three clear paths: Talk to Someone, Just For Me, or Not Now.
              </p>
            </CardContent>
          </Card>
          <Card>
            <CardContent className="p-5 space-y-2">
              <HeartHandshake className="h-5 w-5 text-teal-700" />
              <h2 className="font-semibold text-[#0F2942]">3. Tell Your Story Once</h2>
              <p className="text-sm text-slate-600">
                Students control their approved summary and sharing permissions before a case is routed.
              </p>
            </CardContent>
          </Card>
          <Card>
            <CardContent className="p-5 space-y-2">
              <Layers className="h-5 w-5 text-teal-700" />
              <h2 className="font-semibold text-[#0F2942]">4. ServiceNow Case & SLA Flow</h2>
              <p className="text-sm text-slate-600">
                Syncs consented requests to ServiceNow App Engine custom tables with Day-3 and Day-7 follow-ups.
              </p>
            </CardContent>
          </Card>
        </div>
      </main>
    </div>
  );
}
