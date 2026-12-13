import React, { useEffect, useState } from 'react';
import {
  ArrowLeft,
  Calendar,
  CheckCircle2,
  Layers,
  Lock,
  ShieldCheck,
  UserCheck,
} from 'lucide-react';
import { Link, useParams } from 'react-router-dom';
import {
  CartesianGrid,
  Line,
  LineChart,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { Badge } from '../../components/ui/Badge';
import { Button } from '../../components/ui/Button';
import { Card, CardContent, CardHeader } from '../../components/ui/Card';
import { PageSkeleton } from '../../components/ui/Skeleton';
import { useToast } from '../../components/ui/ToastContext';
import { ReadAloudButton, VoiceTextField } from '../../components/ui/VoiceControls';
import { useI18n } from '../../i18n/I18nContext';
import { api, ApiError } from '../../services/api';
import type { CounsellorCaseDetail } from '../../types';

export function CounsellorCaseDetailPage() {
  const { id } = useParams();
  const { lang, t } = useI18n();
  const { showToast } = useToast();

  const [detail, setDetail] = useState<CounsellorCaseDetail | null>(null);
  const [loading, setLoading] = useState(true);
  const [actionBusy, setActionBusy] = useState(false);

  const [noteText, setNoteText] = useState('');
  const [savingNote, setSavingNote] = useState(false);

  const [apptValue, setApptValue] = useState('');
  const [followupDue, setFollowupDue] = useState('');
  const [followupNote, setFollowupNote] = useState('');
  const [showScheduleBox, setShowScheduleBox] = useState(false);
  const [showFollowupBox, setShowFollowupBox] = useState(false);

  const load = () => {
    if (!id) return;
    api
      .getCounsellorCaseDetail(Number(id))
      .then(setDetail)
      .catch((err) => showToast(err instanceof ApiError ? err.message : t.common.errorGeneric, 'error'))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    load();
  }, [id]);

  if (loading) return <PageSkeleton />;
  if (!detail) {
    return (
      <Card>
        <CardContent className="p-6 text-sm text-red-700">Case not found or access restricted.</CardContent>
      </Card>
    );
  }

  const runAction = async (payload: Record<string, unknown>, successMsg: string) => {
    setActionBusy(true);
    try {
      const updated = await api.performCaseAction(detail.id, payload);
      setDetail(updated);
      showToast(successMsg, 'success');
      setShowScheduleBox(false);
      setShowFollowupBox(false);
    } catch (err) {
      showToast(err instanceof ApiError ? err.message : t.common.errorGeneric, 'error');
    } finally {
      setActionBusy(false);
    }
  };

  const handleSaveNote = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!noteText.trim()) return;
    setSavingNote(true);
    try {
      const created = await api.addCounsellorNote(detail.id, noteText.trim());
      setDetail((prev) =>
        prev ? { ...prev, private_notes: [created, ...prev.private_notes] } : prev
      );
      setNoteText('');
      showToast('Private adviser note saved.', 'success');
    } catch (err) {
      showToast(err instanceof ApiError ? err.message : t.common.errorGeneric, 'error');
    } finally {
      setSavingNote(false);
    }
  };

  const chartData =
    detail.engagement_observations?.map((o) => ({
      name: o.period_label,
      attendance: o.attendance_pct,
    })) || [];

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <Link to="/counsellor/cases" className="inline-flex items-center gap-1.5 text-sm font-medium text-[#0F2942] hover:underline">
          <ArrowLeft className="h-4 w-4" />
          {t.common.back}
        </Link>
        <Badge tone={detail.servicenow_mode === 'live' ? 'green' : 'navy'}>
          <Layers className="h-3.5 w-3.5" />
          {detail.servicenow_mode === 'live' ? t.common.servicenowLive : t.common.servicenowSim} •{' '}
          {detail.servicenow_number}
        </Badge>
      </div>

      {/* Case Header & Workflow Actions */}
      <Card>
        <CardContent className="p-6 space-y-5">
          <div className="flex flex-col gap-3 sm:flex-row sm:items-start sm:justify-between">
            <div>
              <div className="flex flex-wrap items-center gap-2">
                <h1 className="text-2xl font-bold text-[#0F2942]">{detail.case_number}</h1>
                <Badge tone={detail.status === 'closed' ? 'neutral' : 'teal'}>
                  {t.cases.statuses[detail.status]}
                </Badge>
                <Badge
                  tone={
                    detail.priority === 'urgent_human_review'
                      ? 'red'
                      : detail.priority === 'elevated'
                      ? 'amber'
                      : 'neutral'
                  }
                >
                  {t.cases.priorities[detail.priority]}
                </Badge>
              </div>
              <p className="mt-1 text-sm text-slate-700">
                <strong>{detail.student_name}</strong> ({detail.student_code}) • {detail.department_name} •{' '}
                {detail.academic_year}
              </p>
            </div>
            <ReadAloudButton text={detail.student_approved_summary} />
          </div>

          {/* Adviser Actions Bar */}
          <div className="border-t border-slate-100 pt-4 space-y-3">
            <p className="text-xs font-semibold uppercase tracking-wide text-slate-500">
              {t.counsellor.detail.actionsTitle}
            </p>
            <div className="flex flex-wrap gap-2">
              {(!detail.assigned_counsellor_id || detail.status === 'adviser_assigned' || detail.status === 'submitted') && (
                <Button
                  size="sm"
                  variant="primary"
                  disabled={actionBusy}
                  onClick={() => runAction({ action: 'accept' }, 'Case accepted.')}
                >
                  <UserCheck className="h-3.5 w-3.5" />
                  {t.counsellor.detail.acceptBtn}
                </Button>
              )}
              <Button
                size="sm"
                variant="outline"
                disabled={actionBusy || detail.status === 'closed'}
                onClick={() => runAction({ action: 'mark_contacted' }, 'Marked as contacted.')}
              >
                {t.counsellor.detail.contactedBtn}
              </Button>
              <Button
                size="sm"
                variant="subtle"
                disabled={actionBusy || detail.status === 'closed'}
                onClick={() => setShowScheduleBox((v) => !v)}
              >
                <Calendar className="h-3.5 w-3.5" />
                {t.counsellor.detail.scheduleBtn}
              </Button>
              <Button
                size="sm"
                variant="outline"
                disabled={actionBusy || detail.status === 'closed'}
                onClick={() => setShowFollowupBox((v) => !v)}
              >
                {t.counsellor.detail.followupBtn}
              </Button>
              <Button
                size="sm"
                variant="outline"
                disabled={actionBusy || detail.status === 'closed'}
                onClick={() => runAction({ action: 'mark_supported' }, 'Status updated to Support in Progress.')}
              >
                {t.counsellor.detail.supportedBtn}
              </Button>
              {detail.status !== 'closed' && (
                <Button
                  size="sm"
                  variant="ghost"
                  disabled={actionBusy}
                  onClick={() => runAction({ action: 'close' }, 'Case closed cleanly.')}
                >
                  <CheckCircle2 className="h-3.5 w-3.5" />
                  {t.counsellor.detail.closeBtn}
                </Button>
              )}
            </div>

            {showScheduleBox && (
              <div className="rounded-lg border border-teal-200 bg-teal-50/50 p-4 flex flex-wrap items-end gap-3">
                <div>
                  <label className="block text-xs font-medium text-slate-700 mb-1">
                    {t.counsellor.detail.appointmentLabel}
                  </label>
                  <input
                    type="datetime-local"
                    value={apptValue}
                    onChange={(e) => setApptValue(e.target.value)}
                    className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm"
                  />
                </div>
                <Button
                  size="sm"
                  variant="secondary"
                  disabled={!apptValue || actionBusy}
                  onClick={() =>
                    runAction(
                      { action: 'schedule_appointment', appointment_at: new Date(apptValue).toISOString() },
                      'Appointment scheduled and synced with student portal.'
                    )
                  }
                >
                  {t.common.save}
                </Button>
              </div>
            )}

            {showFollowupBox && (
              <div className="rounded-lg border border-slate-200 bg-slate-50 p-4 grid gap-3 sm:grid-cols-3 items-end">
                <div>
                  <label className="block text-xs font-medium text-slate-700 mb-1">
                    {t.counsellor.detail.followupDueLabel}
                  </label>
                  <input
                    type="datetime-local"
                    value={followupDue}
                    onChange={(e) => setFollowupDue(e.target.value)}
                    className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm"
                  />
                </div>
                <div>
                  <label className="block text-xs font-medium text-slate-700 mb-1">
                    {t.counsellor.detail.followupNoteLabel}
                  </label>
                  <input
                    type="text"
                    value={followupNote}
                    onChange={(e) => setFollowupNote(e.target.value)}
                    placeholder="Check-in after first week"
                    className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm"
                  />
                </div>
                <Button
                  size="sm"
                  disabled={!followupDue || actionBusy}
                  onClick={() =>
                    runAction(
                      {
                        action: 'add_followup',
                        followup_due_at: new Date(followupDue).toISOString(),
                        followup_note: followupNote,
                      },
                      'Follow-up reminder added.'
                    )
                  }
                >
                  {t.common.save}
                </Button>
              </div>
            )}
          </div>
        </CardContent>
      </Card>

      {/* A & E: Approved Summary + Contact Preferences */}
      <div className="grid gap-4 md:grid-cols-2">
        <Card>
          <CardHeader>
            <h2 className="text-sm font-semibold text-[#0F2942]">{t.counsellor.detail.approvedSummary}</h2>
          </CardHeader>
          <CardContent className="p-5 space-y-3 text-sm">
            <p className="rounded-lg bg-slate-50 border border-slate-200 p-3.5 text-slate-800">
              {detail.student_approved_summary}
            </p>
            <p className="text-xs text-slate-500">
              {t.cases.consentRef}: <span className="font-mono">{detail.consent_reference}</span>
            </p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <h2 className="text-sm font-semibold text-[#0F2942]">{t.counsellor.detail.contactPrefs}</h2>
          </CardHeader>
          <CardContent className="p-5 space-y-2 text-sm text-slate-700">
            <p>
              <strong>Preferred Method:</strong>{' '}
              {t.supportForm.contactMethods[
                detail.preferred_contact_method as keyof typeof t.supportForm.contactMethods
              ] || detail.preferred_contact_method}
            </p>
            <p>
              <strong>Availability:</strong> {detail.availability}
            </p>
            <p>
              <strong>Support Type:</strong> {detail.preferred_support_type}
            </p>
            <p>
              <strong>Institutional Email:</strong> {detail.student_email}
            </p>
            <div className="pt-2 flex flex-wrap gap-1.5 text-xs">
              <Badge tone={detail.share_engagement_summary ? 'green' : 'neutral'}>
                Engagement: {detail.share_engagement_summary ? 'Consented' : 'Restricted'}
              </Badge>
              <Badge tone={detail.share_baseline_comparison ? 'green' : 'neutral'}>
                Baseline: {detail.share_baseline_comparison ? 'Consented' : 'Restricted'}
              </Badge>
              <Badge tone={detail.share_explainable_signals ? 'green' : 'neutral'}>
                Signals: {detail.share_explainable_signals ? 'Consented' : 'Restricted'}
              </Badge>
            </div>
          </CardContent>
        </Card>
      </div>

      {/* B, C, D: Consent-Gated Analytics & Explainability */}
      {!detail.share_engagement_summary && !detail.share_baseline_comparison && !detail.share_explainable_signals ? (
        <Card className="border-slate-200 bg-slate-50/70">
          <CardContent className="p-5 flex items-center gap-3 text-sm text-slate-700">
            <ShieldCheck className="h-5 w-5 shrink-0 text-teal-700" />
            <p>{t.counsellor.detail.evidenceRestricted}</p>
          </CardContent>
        </Card>
      ) : (
        <Card>
          <CardHeader>
            <h2 className="text-sm font-semibold text-[#0F2942]">{t.counsellor.detail.evidenceTitle}</h2>
          </CardHeader>
          <CardContent className="p-5 space-y-5">
            {detail.baseline && (
              <div className="grid gap-3 sm:grid-cols-3 text-xs">
                <div className="rounded-lg border border-slate-200 p-3">
                  <span className="text-slate-500">Usual Attendance</span>
                  <p className="text-lg font-bold text-[#0F2942]">
                    {Math.round(detail.baseline.baseline_attendance_pct)}%
                  </p>
                </div>
                <div className="rounded-lg border border-slate-200 p-3">
                  <span className="text-slate-500">Usual LMS Activity</span>
                  <p className="text-lg font-bold text-[#0F2942]">
                    {Math.round(detail.baseline.baseline_lms_days)} days/wk
                  </p>
                </div>
                <div className="rounded-lg border border-slate-200 p-3">
                  <span className="text-slate-500">Baseline Confidence</span>
                  <p className="text-lg font-bold capitalize text-[#0F2942]">
                    {detail.baseline.confidence_level}
                  </p>
                </div>
              </div>
            )}

            {detail.explainability && (
              <div className="rounded-lg border border-amber-200 bg-amber-50/50 p-4 space-y-1.5 text-sm">
                <p className="font-semibold text-[#0F2942]">{t.counsellor.detail.explainableTitle}</p>
                <p className="text-slate-800">
                  {lang === 'hi' ? detail.explainability.summary_hi : detail.explainability.summary_en}
                </p>
                <p className="text-xs text-slate-600">{detail.explainability.why_initiated}</p>
              </div>
            )}

            {chartData.length > 0 && (
              <div className="h-56 w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <LineChart data={chartData} margin={{ top: 8, right: 12, left: -12, bottom: 0 }}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                    <XAxis dataKey="name" tick={{ fontSize: 11 }} />
                    <YAxis domain={[0, 100]} unit="%" tick={{ fontSize: 11 }} />
                    <Tooltip />
                    {detail.baseline && (
                      <ReferenceLine
                        y={detail.baseline.baseline_attendance_pct}
                        stroke="#0F2942"
                        strokeDasharray="4 4"
                      />
                    )}
                    <Line type="monotone" dataKey="attendance" stroke="#0D9488" strokeWidth={2.5} />
                  </LineChart>
                </ResponsiveContainer>
              </div>
            )}
          </CardContent>
        </Card>
      )}

      {/* G: Restricted Private Adviser Notes + Timeline + ServiceNow Payload */}
      <div className="grid gap-4 lg:grid-cols-2">
        <Card>
          <CardHeader>
            <div className="flex items-center gap-2">
              <Lock className="h-4 w-4 text-[#0F2942]" />
              <h2 className="text-sm font-semibold text-[#0F2942]">{t.counsellor.detail.privateNotesTitle}</h2>
            </div>
            <p className="text-xs text-slate-500">{t.counsellor.detail.privateNotesDesc}</p>
          </CardHeader>
          <CardContent className="p-5 space-y-4">
            <form onSubmit={handleSaveNote} className="space-y-2.5">
              <VoiceTextField
                multiline
                rows={3}
                value={noteText}
                onChange={setNoteText}
                placeholder={t.counsellor.detail.privateNotePlaceholder}
              />
              <Button type="submit" size="sm" disabled={savingNote || !noteText.trim()}>
                {t.counsellor.detail.saveNoteBtn}
              </Button>
            </form>

            <div className="space-y-2.5 pt-2 border-t border-slate-100">
              {detail.private_notes.map((n) => (
                <div key={n.id} className="rounded-lg bg-slate-50 border border-slate-200 p-3 text-xs space-y-1">
                  <p className="text-slate-800">{n.note_text}</p>
                  <p className="text-[11px] text-slate-500">
                    {n.author_name} • {new Date(n.created_at).toLocaleString()}
                  </p>
                </div>
              ))}
            </div>
          </CardContent>
        </Card>

        <div className="space-y-4">
          <Card>
            <CardHeader>
              <h2 className="text-sm font-semibold text-[#0F2942]">{t.cases.timelineTitle}</h2>
            </CardHeader>
            <CardContent className="p-5 space-y-3">
              {detail.timeline.map((act) => (
                <div key={act.id} className="border-l-2 border-teal-500 pl-3 text-xs space-y-0.5">
                  <p className="text-slate-800">{lang === 'hi' ? act.message_hi : act.message_en}</p>
                  <p className="text-[11px] text-slate-500">{new Date(act.created_at).toLocaleString()}</p>
                </div>
              ))}
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <h2 className="text-sm font-semibold text-[#0F2942]">{t.counsellor.detail.servicenowCard}</h2>
            </CardHeader>
            <CardContent className="p-5 space-y-2 text-xs text-slate-600">
              <p>
                <strong>Record:</strong> {detail.servicenow_number} ({detail.servicenow_sync_status})
              </p>
              <p>
                <strong>Mode:</strong> {detail.servicenow_mode}
              </p>
              <pre className="max-h-40 overflow-auto rounded-lg bg-slate-900 p-3 text-[11px] text-slate-100">
                {JSON.stringify(detail.servicenow_payload, null, 2)}
              </pre>
            </CardContent>
          </Card>
        </div>
      </div>
    </div>
  );
}
