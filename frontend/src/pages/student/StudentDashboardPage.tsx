import React, { useEffect, useState } from 'react';
import { motion } from 'framer-motion';
import {
  Activity,
  ArrowRight,
  BookOpen,
  CalendarCheck,
  CheckCircle2,
  HeartHandshake,
  Info,
  Laptop,
  MessageSquareHeart,
  ShieldCheck,
} from 'lucide-react';
import { Link } from 'react-router-dom';
import {
  Area,
  AreaChart,
  CartesianGrid,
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
import { useI18n } from '../../i18n/I18nContext';
import { api } from '../../services/api';
import type { StudentDashboard } from '../../types';

export function StudentDashboardPage() {
  const { lang, t } = useI18n();
  const [data, setData] = useState<StudentDashboard | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api
      .getStudentDashboard()
      .then(setData)
      .catch((err) => setError(err.message || t.common.errorGeneric))
      .finally(() => setLoading(false));
  }, [t.common.errorGeneric]);

  if (loading) return <PageSkeleton />;
  if (error || !data) {
    return (
      <Card>
        <CardContent className="p-6 text-sm text-red-700">{error || t.common.errorGeneric}</CardContent>
      </Card>
    );
  }

  const firstName = data.first_name;
  const chartData = data.observations.map((o) => ({
    name: o.period_label,
    attendance: o.attendance_pct,
    lmsDays: o.lms_active_days,
    missed: o.assignments_missed,
  }));

  return (
    <motion.div
      initial={{ opacity: 0, y: 6 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.25 }}
      className="space-y-6"
    >
      {/* Welcome Banner */}
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h1 className="text-2xl sm:text-3xl font-bold text-[#0F2942]">
            {t.studentDashboard.goodMorning}, {firstName}
          </h1>
          <p className="mt-1 text-sm text-slate-600">{t.studentDashboard.subtitle}</p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <Badge tone="navy">
            {data.student_code} • {lang === 'hi' ? data.department_name_hi : data.department_name}
          </Badge>
          <Badge tone="neutral">{data.academic_year}</Badge>
        </div>
      </div>

      {/* Non-diagnostic reassurance banner */}
      <div className="flex items-start gap-3 rounded-xl border border-slate-200 bg-white px-4 py-3 text-xs sm:text-sm text-slate-700 shadow-sm">
        <Info className="mt-0.5 h-4 w-4 shrink-0 text-teal-700" />
        <p>{t.studentDashboard.disclaimer}</p>
      </div>

      {/* Private Mirror Notification Card (if active) */}
      {data.active_mirror && (
        <Card className="border-teal-300 bg-gradient-to-r from-teal-50/80 via-white to-white">
          <CardContent className="p-5 sm:p-6 flex flex-col gap-4 md:flex-row md:items-center md:justify-between">
            <div className="space-y-2 max-w-2xl">
              <Badge tone="teal">
                <MessageSquareHeart className="h-3.5 w-3.5" />
                {t.studentDashboard.mirrorPromptTitle}
              </Badge>
              <h2 className="text-lg font-bold text-[#0F2942]">
                {lang === 'hi' ? data.active_mirror.title_hi : data.active_mirror.title_en}
              </h2>
              <p className="text-sm text-slate-700">
                {lang === 'hi' ? data.active_mirror.message_hi : data.active_mirror.message_en}
              </p>
            </div>
            <Link to="/student/mirror" className="shrink-0">
              <Button variant="secondary" size="lg">
                {t.studentDashboard.mirrorPromptCta}
                <ArrowRight className="h-4 w-4" />
              </Button>
            </Link>
          </CardContent>
        </Card>
      )}

      {/* A. Personal Engagement Summary Cards */}
      <div className="grid gap-4 sm:grid-cols-3">
        <Card>
          <CardContent className="p-5 space-y-2">
            <div className="flex items-center justify-between text-slate-500">
              <span className="text-xs font-medium uppercase tracking-wide">{t.studentDashboard.attendanceLabel}</span>
              <CalendarCheck className="h-4 w-4 text-teal-700" />
            </div>
            <p className="text-3xl font-bold text-[#0F2942]">{Math.round(data.current_metrics.attendance_pct)}%</p>
            {data.baseline && (
              <p className="text-xs text-slate-600">
                {t.studentDashboard.baselineComparison}:{' '}
                <span className="font-semibold text-slate-900">
                  {Math.round(data.baseline.baseline_attendance_pct)}%
                </span>
              </p>
            )}
          </CardContent>
        </Card>

        <Card>
          <CardContent className="p-5 space-y-2">
            <div className="flex items-center justify-between text-slate-500">
              <span className="text-xs font-medium uppercase tracking-wide">{t.studentDashboard.lmsLabel}</span>
              <Laptop className="h-4 w-4 text-teal-700" />
            </div>
            <p className="text-3xl font-bold text-[#0F2942]">
              {data.current_metrics.lms_active_days}{' '}
              <span className="text-sm font-medium text-slate-600">{t.studentDashboard.daysPerWeek}</span>
            </p>
            {data.baseline && (
              <p className="text-xs text-slate-600">
                {t.studentDashboard.baselineComparison}:{' '}
                <span className="font-semibold text-slate-900">
                  {Math.round(data.baseline.baseline_lms_days)} {t.studentDashboard.daysPerWeek}
                </span>
              </p>
            )}
          </CardContent>
        </Card>

        <Card>
          <CardContent className="p-5 space-y-2">
            <div className="flex items-center justify-between text-slate-500">
              <span className="text-xs font-medium uppercase tracking-wide">{t.studentDashboard.assignmentsLabel}</span>
              <CheckCircle2 className="h-4 w-4 text-teal-700" />
            </div>
            <p className="text-3xl font-bold text-[#0F2942]">
              {data.current_metrics.assignments_submitted_recent}/{data.current_metrics.assignments_due_recent}
            </p>
            <p className="text-xs text-slate-600">
              {data.current_metrics.assignments_missed_recent} {t.studentDashboard.missedCount}
            </p>
          </CardContent>
        </Card>
      </div>

      {/* B. Weekly Trend Chart */}
      <Card>
        <CardHeader className="flex flex-col gap-2 sm:flex-row sm:items-center sm:justify-between">
          <div>
            <h2 className="text-base font-semibold text-[#0F2942]">{t.studentDashboard.trendsTitle}</h2>
            <p className="text-xs text-slate-500">{t.studentDashboard.trendsSubtitle}</p>
          </div>
          <Link to="/student/my-pattern">
            <Button variant="outline" size="sm">
              <Activity className="h-3.5 w-3.5" />
              {t.nav.myPattern}
            </Button>
          </Link>
        </CardHeader>
        <CardContent className="pt-4">
          <div className="h-64 w-full" aria-label="Weekly attendance trend chart">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={chartData} margin={{ top: 10, right: 16, left: -12, bottom: 0 }}>
                <defs>
                  <linearGradient id="attFill" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#0D9488" stopOpacity={0.22} />
                    <stop offset="95%" stopColor="#0D9488" stopOpacity={0.02} />
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                <XAxis dataKey="name" tick={{ fontSize: 12, fill: '#475569' }} />
                <YAxis domain={[0, 100]} tick={{ fontSize: 12, fill: '#475569' }} unit="%" />
                <Tooltip />
                {data.baseline && (
                  <ReferenceLine
                    y={data.baseline.baseline_attendance_pct}
                    stroke="#0F2942"
                    strokeDasharray="4 4"
                    label={{
                      value: `${t.studentDashboard.baselineComparison} (${Math.round(
                        data.baseline.baseline_attendance_pct
                      )}%)`,
                      position: 'insideTopRight',
                      fill: '#0F2942',
                      fontSize: 11,
                    }}
                  />
                )}
                <Area
                  type="monotone"
                  dataKey="attendance"
                  name={t.studentDashboard.attendanceLabel}
                  stroke="#0D9488"
                  strokeWidth={2.5}
                  fill="url(#attFill)"
                />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </CardContent>
      </Card>

      {/* D & E. Support & Privacy Action Cards */}
      <div className="grid gap-4 md:grid-cols-2">
        <Card>
          <CardContent className="p-5 space-y-4">
            <div className="flex items-start justify-between gap-2">
              <div className="flex items-center gap-2.5">
                <div className="rounded-lg bg-teal-50 p-2 text-teal-700">
                  <HeartHandshake className="h-5 w-5" />
                </div>
                <div>
                  <h3 className="text-base font-semibold text-[#0F2942]">{t.studentDashboard.supportCardTitle}</h3>
                  <p className="text-xs text-slate-600">{t.studentDashboard.supportCardDesc}</p>
                </div>
              </div>
              <Badge tone="navy">
                {data.active_cases_count} {t.studentDashboard.activeRequests}
              </Badge>
            </div>
            <div className="flex flex-wrap gap-2.5">
              <Link to="/student/support">
                <Button variant="primary" size="sm">
                  {t.studentDashboard.requestSupportBtn}
                </Button>
              </Link>
              <Link to="/student/cases">
                <Button variant="outline" size="sm">
                  {t.studentDashboard.viewCasesBtn}
                </Button>
              </Link>
              <Link to="/student/resources">
                <Button variant="ghost" size="sm">
                  <BookOpen className="h-3.5 w-3.5" />
                  {t.studentDashboard.exploreResourcesBtn}
                </Button>
              </Link>
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardContent className="p-5 space-y-4">
            <div className="flex items-start justify-between gap-2">
              <div className="flex items-center gap-2.5">
                <div className="rounded-lg bg-slate-100 p-2 text-[#0F2942]">
                  <ShieldCheck className="h-5 w-5" />
                </div>
                <div>
                  <h3 className="text-base font-semibold text-[#0F2942]">{t.studentDashboard.privacyCardTitle}</h3>
                  <p className="text-xs text-slate-600">{t.studentDashboard.privacyCardDesc}</p>
                </div>
              </div>
              <Badge tone={data.consent.engagement_analytics_enabled ? 'green' : 'neutral'}>
                {data.consent.consent_reference}
              </Badge>
            </div>
            <div className="flex flex-wrap gap-2.5">
              <Link to="/student/settings">
                <Button variant="outline" size="sm">
                  {t.studentDashboard.manageConsentBtn}
                </Button>
              </Link>
              <Link to="/privacy">
                <Button variant="ghost" size="sm">
                  {t.common.privacyLink}
                </Button>
              </Link>
            </div>
          </CardContent>
        </Card>
      </div>
    </motion.div>
  );
}
