import React, { useEffect, useState } from 'react';
import { Mic, RotateCcw, ShieldCheck } from 'lucide-react';
import { Button } from '../../components/ui/Button';
import { Card, CardContent, CardHeader } from '../../components/ui/Card';
import { LanguageSelector } from '../../components/ui/LanguageSelector';
import { PageSkeleton } from '../../components/ui/Skeleton';
import { useToast } from '../../components/ui/ToastContext';
import { useAuth } from '../../hooks/AuthContext';
import { useI18n } from '../../i18n/I18nContext';
import { api } from '../../services/api';
import type { ConsentRecord, Department } from '../../types';

export function StudentSettingsPage() {
  const { user, updateLocalUser } = useAuth();
  const { t } = useI18n();
  const { showToast } = useToast();

  const [consent, setConsent] = useState<ConsentRecord | null>(null);
  const [departments, setDepartments] = useState<Department[]>([]);
  const [selectedDeptId, setSelectedDeptId] = useState<string>('');
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    Promise.all([api.getConsent(), api.getDepartments()])
      .then(([c, depts]) => {
        setConsent(c);
        setDepartments(depts);
        const current = depts.find((d) => d.name === user?.department_name);
        if (current) setSelectedDeptId(String(current.id));
      })
      .finally(() => setLoading(false));
  }, [user?.department_name]);

  if (loading || !consent) return <PageSkeleton />;

  const toggleVoice = async () => {
    const next = !user?.voice_input_enabled;
    updateLocalUser({ voice_input_enabled: next });
    await api.updatePreferences({ voice_input_enabled: next });
    showToast(t.settings.consentUpdated, 'success');
  };

  const handleDeptChange = async (deptId: string) => {
    setSelectedDeptId(deptId);
    const updated = await api.updatePreferences({ department_id: Number(deptId) });
    updateLocalUser({ department_name: updated.department_name, department_name_hi: updated.department_name_hi });
    showToast(t.settings.consentUpdated, 'success');
  };

  const saveConsent = async (patch: Partial<ConsentRecord>) => {
    setSaving(true);
    try {
      const updated = await api.updateConsent(patch);
      setConsent(updated);
      showToast(t.settings.consentUpdated, 'success');
    } catch {
      showToast(t.common.errorGeneric, 'error');
    } finally {
      setSaving(false);
    }
  };

  const handleDemoReset = async () => {
    if (!window.confirm(t.common.resetDemoConfirm)) return;
    try {
      await api.resetDemo();
      showToast(t.common.resetDemoSuccess, 'success');
    } catch {
      showToast(t.common.errorGeneric, 'error');
    }
  };

  return (
    <div className="mx-auto max-w-3xl space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-[#0F2942]">{t.settings.title}</h1>
        <p className="mt-1 text-sm text-slate-600">{t.settings.subtitle}</p>
      </div>

      {/* Language & Accessibility */}
      <Card>
        <CardHeader>
          <h2 className="text-base font-semibold text-[#0F2942]">{t.settings.languageTitle}</h2>
        </CardHeader>
        <CardContent className="p-5 space-y-5">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div>
              <p className="text-sm font-medium text-slate-900">{t.common.language}</p>
              <p className="text-xs text-slate-500">English / हिन्दी</p>
            </div>
            <LanguageSelector />
          </div>

          <div className="flex flex-wrap items-center justify-between gap-3 border-t border-slate-100 pt-4">
            <div className="max-w-md">
              <p className="flex items-center gap-2 text-sm font-medium text-slate-900">
                <Mic className="h-4 w-4 text-teal-700" />
                {t.settings.voiceTitle}
              </p>
              <p className="text-xs text-slate-500">{t.settings.voiceDesc}</p>
            </div>
            <Button
              type="button"
              variant={user?.voice_input_enabled ? 'secondary' : 'outline'}
              size="sm"
              onClick={toggleVoice}
            >
              {user?.voice_input_enabled ? 'Enabled' : 'Disabled'}
            </Button>
          </div>

          {departments.length > 0 && (
            <div className="flex flex-wrap items-center justify-between gap-3 border-t border-slate-100 pt-4">
              <div>
                <p className="text-sm font-medium text-slate-900">Department</p>
                <p className="text-xs text-slate-500">{user?.program_name}</p>
              </div>
              <select
                value={selectedDeptId}
                onChange={(e) => handleDeptChange(e.target.value)}
                className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm text-slate-800"
              >
                {departments.map((d) => (
                  <option key={d.id} value={d.id}>
                    {d.name}
                  </option>
                ))}
              </select>
            </div>
          )}
        </CardContent>
      </Card>

      {/* Granular Consent Controls */}
      <Card>
        <CardHeader className="flex flex-wrap items-center justify-between gap-2">
          <div className="flex items-center gap-2">
            <ShieldCheck className="h-5 w-5 text-teal-700" />
            <h2 className="text-base font-semibold text-[#0F2942]">{t.settings.consentTitle}</h2>
          </div>
          <span className="font-mono text-xs text-slate-500">{consent.consent_reference}</span>
        </CardHeader>
        <CardContent className="p-5 space-y-4">
          {[
            {
              key: 'engagement_analytics_enabled' as const,
              label: t.settings.analyticsToggle,
              checked: consent.engagement_analytics_enabled,
            },
            {
              key: 'mirror_checkins_enabled' as const,
              label: t.settings.mirrorToggle,
              checked: consent.mirror_checkins_enabled,
            },
            {
              key: 'share_baseline_with_adviser' as const,
              label: t.settings.baselineShareToggle,
              checked: consent.share_baseline_with_adviser,
            },
            {
              key: 'share_signals_with_adviser' as const,
              label: t.settings.signalsShareToggle,
              checked: consent.share_signals_with_adviser,
            },
            {
              key: 'allow_followup_reminders' as const,
              label: t.settings.followupToggle,
              checked: consent.allow_followup_reminders,
            },
          ].map((item) => (
            <label
              key={item.key}
              className="flex items-start justify-between gap-4 rounded-lg border border-slate-200 p-3.5 cursor-pointer hover:bg-slate-50"
            >
              <span className="text-sm text-slate-800">{item.label}</span>
              <input
                type="checkbox"
                disabled={saving}
                checked={item.checked}
                onChange={(e) => saveConsent({ [item.key]: e.target.checked })}
                className="mt-0.5 h-5 w-5 shrink-0 rounded border-slate-300 text-teal-700 focus:ring-teal-600"
              />
            </label>
          ))}
        </CardContent>
      </Card>

      {/* Demo Data Reset (Development / Demo Mode) */}
      <Card>
        <CardContent className="p-5 flex flex-wrap items-center justify-between gap-3">
          <div>
            <p className="text-sm font-semibold text-[#0F2942]">{t.common.resetDemo}</p>
            <p className="text-xs text-slate-500">
              Restores Arjun Sharma&apos;s initial Mirror notification and seeded demo cases.
            </p>
          </div>
          <Button type="button" variant="outline" size="sm" onClick={handleDemoReset}>
            <RotateCcw className="h-3.5 w-3.5" />
            {t.common.resetDemo}
          </Button>
        </CardContent>
      </Card>
    </div>
  );
}
