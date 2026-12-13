import React, { useEffect, useState } from 'react';
import {
  AlertTriangle,
  ArrowLeft,
  Calendar,
  CheckCircle2,
  Clock,
  Layers,
  MapPin,
  UserCheck,
} from 'lucide-react';
import { Link, useParams } from 'react-router-dom';
import { Badge } from '../../components/ui/Badge';
import { Button } from '../../components/ui/Button';
import { Card, CardContent, CardHeader } from '../../components/ui/Card';
import { PageSkeleton } from '../../components/ui/Skeleton';
import { useToast } from '../../components/ui/ToastContext';
import { VoiceTextField } from '../../components/ui/VoiceControls';
import { useI18n } from '../../i18n/I18nContext';
import { api, ApiError } from '../../services/api';
import type { SupportRequest } from '../../types';

const JOURNEY_STEPS: SupportRequest['status'][] = [
  'submitted',
  'adviser_assigned',
  'initial_contact_pending',
  'appointment_scheduled',
  'support_in_progress',
  'closed',
];

export function StudentCaseDetailPage() {
  const { id } = useParams();
  const { lang, t } = useI18n();
  const { showToast } = useToast();

  const [item, setItem] = useState<SupportRequest | null>(null);
  const [loading, setLoading] = useState(true);
  const [showWorseningBox, setShowWorseningBox] = useState(false);
  const [worseningReason, setWorseningReason] = useState('');
  const [sendingWorsening, setSendingWorsening] = useState(false);

  const load = () => {
    if (!id) return;
    api
      .getMySupportRequest(Number(id))
      .then(setItem)
      .catch((err) => showToast(err instanceof ApiError ? err.message : t.common.errorGeneric, 'error'))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    load();
  }, [id]);

  if (loading) return <PageSkeleton />;
  if (!item) {
    return (
      <Card>
        <CardContent className="p-6 text-sm text-slate-600">Support request not found.</CardContent>
      </Card>
    );
  }

  const currentStepIdx = Math.max(0, JOURNEY_STEPS.indexOf(item.status));

  const handleWorseningSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (worseningReason.trim().length < 5) {
      showToast('Please briefly describe what changed (at least 5 characters).', 'error');
      return;
    }
    setSendingWorsening(true);
    try {
      const updated = await api.reportWorsening(item.id, worseningReason.trim());
      setItem(updated);
      setShowWorseningBox(false);
      setWorseningReason('');
      showToast('Priority human attention requested. Your adviser has been notified.', 'success');
    } catch (err) {
      showToast(err instanceof ApiError ? err.message : t.common.errorGeneric, 'error');
    } finally {
      setSendingWorsening(false);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <Link to="/student/cases" className="inline-flex items-center gap-1.5 text-sm font-medium text-[#0F2942] hover:underline">
          <ArrowLeft className="h-4 w-4" />
          {t.common.back}
        </Link>
        <Badge tone={item.servicenow_mode === 'live' ? 'green' : 'navy'}>
          <Layers className="h-3.5 w-3.5" />
          {item.servicenow_mode === 'live' ? t.common.servicenowLive : t.common.servicenowSim} •{' '}
          {item.servicenow_number}
        </Badge>
      </div>

      {/* Header Card */}
      <Card>
        <CardContent className="p-6 space-y-4">
          <div className="flex flex-wrap items-start justify-between gap-3">
            <div>
              <p className="text-xs font-medium text-slate-500">{t.cases.requestId}</p>
              <h1 className="text-2xl font-bold text-[#0F2942]">{item.case_number}</h1>
            </div>
            <div className="flex flex-wrap items-center gap-2">
              <Badge tone={item.status === 'closed' ? 'neutral' : 'teal'}>
                {t.cases.statuses[item.status]}
              </Badge>
              <Badge tone={item.priority === 'urgent_human_review' ? 'red' : item.priority === 'elevated' ? 'amber' : 'neutral'}>
                {t.cases.priorities[item.priority]}
              </Badge>
            </div>
          </div>

          {/* 6-step Visual Journey Tracker */}
          <div className="pt-2">
            <div className="grid gap-2 sm:grid-cols-6">
              {JOURNEY_STEPS.map((st, idx) => {
                const done = idx <= currentStepIdx;
                const active = idx === currentStepIdx;
                return (
                  <div
                    key={st}
                    className={`rounded-lg border p-2.5 text-xs transition-colors ${
                      active
                        ? 'border-teal-600 bg-teal-50 text-[#0F2942] font-semibold'
                        : done
                        ? 'border-emerald-200 bg-emerald-50/60 text-emerald-900'
                        : 'border-slate-200 bg-slate-50 text-slate-400'
                    }`}
                  >
                    <div className="flex items-center gap-1.5 mb-1">
                      {done ? <CheckCircle2 className="h-3.5 w-3.5 text-teal-700" /> : <Clock className="h-3.5 w-3.5" />}
                      <span>0{idx + 1}</span>
                    </div>
                    <p className="leading-snug">{t.cases.statuses[st]}</p>
                  </div>
                );
              })}
            </div>
          </div>
        </CardContent>
      </Card>

      {/* Adviser & Appointment Info */}
      <div className="grid gap-4 md:grid-cols-2">
        <Card>
          <CardHeader>
            <h2 className="text-sm font-semibold text-[#0F2942]">{t.cases.assignedAdviser}</h2>
          </CardHeader>
          <CardContent className="p-5 space-y-2.5 text-sm">
            <div className="flex items-center gap-2.5">
              <UserCheck className="h-5 w-5 text-teal-700" />
              <div>
                <p className="font-semibold text-slate-900">
                  {item.assigned_adviser_name || t.cases.unassigned}
                </p>
                {item.assigned_adviser_title && (
                  <p className="text-xs text-slate-600">{item.assigned_adviser_title}</p>
                )}
              </div>
            </div>
            {item.assigned_adviser_office && (
              <p className="flex items-center gap-2 text-xs text-slate-600">
                <MapPin className="h-4 w-4 text-slate-400" />
                {item.assigned_adviser_office}
              </p>
            )}
            {item.appointment_at && (
              <div className="mt-2 rounded-lg border border-teal-200 bg-teal-50 px-3.5 py-2.5 text-xs text-teal-950 flex items-center gap-2">
                <Calendar className="h-4 w-4 text-teal-700" />
                <span>
                  <strong>{t.cases.appointmentScheduled}:</strong>{' '}
                  {new Date(item.appointment_at).toLocaleString()}
                </span>
              </div>
            )}
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <h2 className="text-sm font-semibold text-[#0F2942]">{t.cases.sharedContext}</h2>
          </CardHeader>
          <CardContent className="p-5 space-y-2.5 text-sm">
            <p className="text-slate-700">{item.student_approved_summary}</p>
            <p className="text-xs text-slate-500">
              {t.cases.consentRef}: <span className="font-mono">{item.consent_reference}</span>
            </p>
          </CardContent>
        </Card>
      </div>

      {/* Live Timeline + Follow-ups */}
      <div className="grid gap-4 md:grid-cols-2">
        <Card>
          <CardHeader>
            <h2 className="text-sm font-semibold text-[#0F2942]">{t.cases.timelineTitle}</h2>
          </CardHeader>
          <CardContent className="p-5 space-y-3">
            {item.timeline.map((entry) => (
              <div key={entry.id} className="border-l-2 border-teal-500 pl-3.5 py-0.5 space-y-0.5">
                <p className="text-sm text-slate-800">
                  {lang === 'hi' ? entry.message_hi : entry.message_en}
                </p>
                <p className="text-[11px] text-slate-500">
                  {new Date(entry.created_at).toLocaleString()}
                </p>
              </div>
            ))}
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <h2 className="text-sm font-semibold text-[#0F2942]">{t.cases.followupsTitle}</h2>
          </CardHeader>
          <CardContent className="p-5 space-y-3">
            {item.followups.length === 0 ? (
              <p className="text-xs text-slate-500">Follow-up reminders disabled in consent settings.</p>
            ) : (
              item.followups.map((fu) => (
                <div key={fu.id} className="flex items-center justify-between rounded-lg border border-slate-200 p-3 text-xs">
                  <div>
                    <p className="font-semibold text-slate-900 uppercase">{fu.reminder_type.replace('_', '-')}</p>
                    <p className="text-slate-600">{fu.note}</p>
                  </div>
                  <div className="text-right">
                    <Badge tone={fu.status === 'completed' ? 'green' : 'neutral'}>{fu.status}</Badge>
                    <p className="mt-1 text-[11px] text-slate-500">
                      {new Date(fu.due_at).toLocaleDateString()}
                    </p>
                  </div>
                </div>
              ))
            )}
          </CardContent>
        </Card>
      </div>

      {/* Worsening / Priority Human Attention Route */}
      {item.status !== 'closed' && (
        <Card className="border-amber-200 bg-amber-50/40">
          <CardContent className="p-5 space-y-3">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div className="flex items-center gap-2 text-amber-950">
                <AlertTriangle className="h-5 w-5 text-amber-700" />
                <span className="text-sm font-semibold">{t.cases.worseningBtn}</span>
              </div>
              {!showWorseningBox && (
                <Button variant="outline" size="sm" onClick={() => setShowWorseningBox(true)}>
                  {t.cases.worseningSubmit}
                </Button>
              )}
            </div>

            {showWorseningBox && (
              <form onSubmit={handleWorseningSubmit} className="space-y-3 pt-2">
                <VoiceTextField
                  multiline
                  rows={3}
                  value={worseningReason}
                  onChange={setWorseningReason}
                  placeholder={t.cases.worseningPlaceholder}
                />
                <div className="flex gap-2">
                  <Button type="submit" variant="danger" size="sm" disabled={sendingWorsening}>
                    {t.cases.worseningSubmit}
                  </Button>
                  <Button type="button" variant="ghost" size="sm" onClick={() => setShowWorseningBox(false)}>
                    {t.common.cancel}
                  </Button>
                </div>
              </form>
            )}
          </CardContent>
        </Card>
      )}

      {/* Interim Resources */}
      <Card>
        <CardContent className="p-5 flex flex-wrap items-center justify-between gap-3">
          <div>
            <p className="text-sm font-semibold text-[#0F2942]">{t.cases.interimResources}</p>
            <p className="text-xs text-slate-600">{t.resources.urgentBoxDesc}</p>
          </div>
          <Link to="/student/resources">
            <Button variant="outline" size="sm">
              {t.studentDashboard.exploreResourcesBtn}
            </Button>
          </Link>
        </CardContent>
      </Card>
    </div>
  );
}
