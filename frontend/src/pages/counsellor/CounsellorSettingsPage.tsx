import React, { useEffect, useState } from 'react';
import { Mic, RotateCcw, UserCheck } from 'lucide-react';
import { Button } from '../../components/ui/Button';
import { Card, CardContent, CardHeader } from '../../components/ui/Card';
import { LanguageSelector } from '../../components/ui/LanguageSelector';
import { PageSkeleton } from '../../components/ui/Skeleton';
import { useToast } from '../../components/ui/ToastContext';
import { useAuth } from '../../hooks/AuthContext';
import { useI18n } from '../../i18n/I18nContext';
import { api } from '../../services/api';

export function CounsellorSettingsPage() {
  const { user, updateLocalUser } = useAuth();
  const { t } = useI18n();
  const { showToast } = useToast();

  const [isAvailable, setIsAvailable] = useState(true);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api
      .getCounsellorDashboard()
      .then((d) => setIsAvailable(d.is_available))
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <PageSkeleton />;

  const toggleAvailability = async () => {
    const next = !isAvailable;
    setIsAvailable(next);
    await api.updateCounsellorProfile({ is_available: next });
    showToast(t.settings.consentUpdated, 'success');
  };

  const toggleVoice = async () => {
    const next = !user?.voice_input_enabled;
    updateLocalUser({ voice_input_enabled: next });
    await api.updatePreferences({ voice_input_enabled: next });
    showToast(t.settings.consentUpdated, 'success');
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
        <p className="mt-1 text-sm text-slate-600">{user?.staff_title} • {user?.office_location}</p>
      </div>

      <Card>
        <CardHeader>
          <h2 className="text-base font-semibold text-[#0F2942]">Adviser Availability & Capacity Routing</h2>
        </CardHeader>
        <CardContent className="p-5 space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div className="flex items-center gap-2.5">
              <UserCheck className="h-5 w-5 text-teal-700" />
              <div>
                <p className="text-sm font-medium text-slate-900">
                  {isAvailable ? t.counsellor.availableBadge : t.counsellor.unavailableBadge}
                </p>
                <p className="text-xs text-slate-500">
                  Controls whether capacity-aware ServiceNow routing assigns new cases to you.
                </p>
              </div>
            </div>
            <Button
              type="button"
              variant={isAvailable ? 'secondary' : 'outline'}
              size="sm"
              onClick={toggleAvailability}
            >
              {isAvailable ? 'Available' : 'Paused'}
            </Button>
          </div>
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <h2 className="text-base font-semibold text-[#0F2942]">{t.settings.languageTitle}</h2>
        </CardHeader>
        <CardContent className="p-5 space-y-4">
          <div className="flex items-center justify-between">
            <span className="text-sm font-medium text-slate-900">{t.common.language}</span>
            <LanguageSelector />
          </div>
          <div className="flex items-center justify-between border-t border-slate-100 pt-4">
            <div>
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
        </CardContent>
      </Card>

      <Card>
        <CardContent className="p-5 flex flex-wrap items-center justify-between gap-3">
          <div>
            <p className="text-sm font-semibold text-[#0F2942]">{t.common.resetDemo}</p>
            <p className="text-xs text-slate-500">Restore synthetic hackathon dataset to clean initial state.</p>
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
