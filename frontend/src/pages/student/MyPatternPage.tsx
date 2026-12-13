import React, { useEffect, useState } from 'react';
import { Activity, CheckCircle2, Info, Shield } from 'lucide-react';
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { Badge } from '../../components/ui/Badge';
import { Card, CardContent, CardHeader } from '../../components/ui/Card';
import { PageSkeleton } from '../../components/ui/Skeleton';
import { ReadAloudButton } from '../../components/ui/VoiceControls';
import { useI18n } from '../../i18n/I18nContext';
import { api } from '../../services/api';
import type { MyPatternData } from '../../types';

export function MyPatternPage() {
  const { lang, t } = useI18n();
  const [data, setData] = useState<MyPatternData | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api
      .getMyPattern()
      .then(setData)
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <PageSkeleton />;
  if (!data || !data.baseline || data.observations.length === 0) {
    return (
      <Card>
        <CardContent className="p-8 text-center text-sm text-slate-600">{t.myPattern.noData}</CardContent>
      </Card>
    );
  }

  const latest = data.observations[data.observations.length - 1];
  const recent2Missed = data.observations
    .slice(-2)
    .reduce((acc, o) => acc + o.assignments_missed, 0);

  const confidenceTone =
    data.baseline.confidence_level === 'established'
      ? 'green'
      : data.baseline.confidence_level === 'provisional'
      ? 'teal'
      : 'amber';

  const chartData = data.observations.map((o) => ({
    name: o.period_label,
    attendance: o.attendance_pct,
    lms: o.lms_active_days,
    submitted: o.assignments_submitted,
    missed: o.assignments_missed,
  }));

  const exp = data.latest_explanation;
  const explanationText = exp ? (lang === 'hi' ? exp.summary_hi : exp.summary_en) : '';

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-start sm:justify-between">
        <div>
          <h1 className="text-2xl font-bold text-[#0F2942]">{t.myPattern.title}</h1>
          <p className="mt-1 text-sm text-slate-600 max-w-2xl">{t.myPattern.subtitle}</p>
        </div>
        <Badge tone={confidenceTone} className="self-start">
          <Activity className="h-3.5 w-3.5" />
          {data.baseline.confidence_level.toUpperCase()} ({data.baseline.observation_count} periods)
        </Badge>
      </div>

      {/* Confidence explanation */}
      <Card>
        <CardContent className="p-4 flex items-start gap-3">
          <Shield className="mt-0.5 h-5 w-5 shrink-0 text-teal-700" />
          <div>
            <p className="text-sm font-semibold text-[#0F2942]">{t.myPattern.confidenceTitle}</p>
            <p className="text-xs sm:text-sm text-slate-600">
              {t.myPattern.confidenceLevels[data.baseline.confidence_level]}
            </p>
          </div>
        </CardContent>
      </Card>

      {/* Usual vs Recent Comparison Cards */}
      <div className="grid gap-4 sm:grid-cols-3">
        <Card>
          <CardContent className="p-5 space-y-2">
            <p className="text-xs font-medium text-slate-500">{t.myPattern.usualAttendance}</p>
            <p className="text-2xl font-bold text-[#0F2942]">
              {Math.round(data.baseline.baseline_attendance_pct)}%
            </p>
            <p className="text-xs text-slate-600">
              {t.myPattern.recentAttendance}:{' '}
              <span className="font-semibold text-slate-900">{Math.round(latest.attendance_pct)}%</span>
            </p>
          </CardContent>
        </Card>

        <Card>
          <CardContent className="p-5 space-y-2">
            <p className="text-xs font-medium text-slate-500">{t.myPattern.usualLms}</p>
            <p className="text-2xl font-bold text-[#0F2942]">
              {Math.round(data.baseline.baseline_lms_days)} {t.studentDashboard.daysPerWeek}
            </p>
            <p className="text-xs text-slate-600">
              {t.myPattern.recentLms}:{' '}
              <span className="font-semibold text-slate-900">
                {latest.lms_active_days} {t.studentDashboard.daysPerWeek}
              </span>
            </p>
          </CardContent>
        </Card>

        <Card>
          <CardContent className="p-5 space-y-2">
            <p className="text-xs font-medium text-slate-500">{t.myPattern.usualMissed}</p>
            <p className="text-2xl font-bold text-[#0F2942]">
              {data.baseline.baseline_missed_assignments.toFixed(1)} / period
            </p>
            <p className="text-xs text-slate-600">
              {t.myPattern.recentMissed}:{' '}
              <span className="font-semibold text-slate-900">{recent2Missed}</span>
            </p>
          </CardContent>
        </Card>
      </div>

      {/* Explainable Pattern Summary */}
      {exp && (
        <Card className="border-slate-200">
          <CardHeader className="flex flex-wrap items-center justify-between gap-2">
            <h2 className="text-base font-semibold text-[#0F2942]">{t.myPattern.whyTitle}</h2>
            <ReadAloudButton text={explanationText} />
          </CardHeader>
          <CardContent className="p-5 space-y-4">
            <p className="rounded-lg bg-slate-50 border border-slate-200 p-4 text-sm text-slate-800 leading-relaxed">
              {explanationText}
            </p>

            <div className="grid gap-3 sm:grid-cols-2 text-xs sm:text-sm">
              <div className="rounded-lg border border-slate-200 p-3.5">
                <p className="font-semibold text-slate-900">{t.myPattern.normalPattern}</p>
                <p className="mt-1 text-slate-600">{exp.normal_pattern}</p>
              </div>
              <div className="rounded-lg border border-slate-200 p-3.5">
                <p className="font-semibold text-slate-900">{t.myPattern.currentPattern}</p>
                <p className="mt-1 text-slate-600">{exp.current_pattern}</p>
              </div>
              <div className="rounded-lg border border-slate-200 p-3.5">
                <p className="font-semibold text-slate-900">{t.myPattern.duration}</p>
                <p className="mt-1 text-slate-600">{exp.duration_text}</p>
              </div>
              <div className="rounded-lg border border-slate-200 p-3.5">
                <p className="font-semibold text-slate-900">{t.myPattern.whyInitiated}</p>
                <p className="mt-1 text-slate-600">{exp.why_initiated}</p>
              </div>
            </div>

            <div className="grid gap-2 sm:grid-cols-2">
              {exp.contributing_indicators.map((ind) => (
                <div
                  key={ind.key}
                  className="flex items-center justify-between rounded-lg border border-slate-200 px-3.5 py-2.5 text-xs"
                >
                  <div className="flex items-center gap-2">
                    <CheckCircle2
                      className={`h-4 w-4 ${ind.triggered ? 'text-amber-600' : 'text-emerald-600'}`}
                    />
                    <span className="font-medium text-slate-800">
                      {lang === 'hi' ? ind.label_hi : ind.label_en}
                    </span>
                  </div>
                  <span className="text-slate-600">
                    {ind.baseline_value} → <strong>{ind.current_value}</strong>
                  </span>
                </div>
              ))}
            </div>
          </CardContent>
        </Card>
      )}

      {/* Charts Grid */}
      <div className="grid gap-6 lg:grid-cols-2">
        <Card>
          <CardHeader>
            <h3 className="text-sm font-semibold text-[#0F2942]">{t.myPattern.chartAttendance}</h3>
          </CardHeader>
          <CardContent className="pt-4">
            <div className="h-60 w-full">
              <ResponsiveContainer width="100%" height="100%">
                <LineChart data={chartData} margin={{ top: 8, right: 12, left: -12, bottom: 0 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                  <XAxis dataKey="name" tick={{ fontSize: 11 }} />
                  <YAxis domain={[0, 100]} unit="%" tick={{ fontSize: 11 }} />
                  <Tooltip />
                  <ReferenceLine
                    y={data.baseline.baseline_attendance_pct}
                    stroke="#0F2942"
                    strokeDasharray="4 4"
                  />
                  <Line type="monotone" dataKey="attendance" stroke="#0D9488" strokeWidth={2.5} dot={{ r: 3 }} />
                </LineChart>
              </ResponsiveContainer>
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <h3 className="text-sm font-semibold text-[#0F2942]">{t.myPattern.chartLms}</h3>
          </CardHeader>
          <CardContent className="pt-4">
            <div className="h-60 w-full">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={chartData} margin={{ top: 8, right: 12, left: -12, bottom: 0 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                  <XAxis dataKey="name" tick={{ fontSize: 11 }} />
                  <YAxis domain={[0, 7]} tick={{ fontSize: 11 }} />
                  <Tooltip />
                  <Legend />
                  <Bar dataKey="lms" name="LMS Days" fill="#1B4965" radius={[4, 4, 0, 0]} />
                  <Bar dataKey="missed" name="Missed Tasks" fill="#D97706" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </CardContent>
        </Card>
      </div>

      {/* Disclaimer */}
      <div className="flex items-start gap-2.5 rounded-xl border border-slate-200 bg-white p-4 text-xs text-slate-600">
        <Info className="mt-0.5 h-4 w-4 shrink-0 text-teal-700" />
        <p>{lang === 'hi' ? data.disclaimer_hi : data.disclaimer_en}</p>
      </div>
    </div>
  );
}
