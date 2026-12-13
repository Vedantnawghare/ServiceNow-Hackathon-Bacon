import React, { useEffect, useState } from 'react';
import { ShieldCheck } from 'lucide-react';
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { Badge } from '../../components/ui/Badge';
import { Card, CardContent, CardHeader } from '../../components/ui/Card';
import { PageSkeleton } from '../../components/ui/Skeleton';
import { useI18n } from '../../i18n/I18nContext';
import { api } from '../../services/api';
import type { AggregateInsights } from '../../types';

export function CounsellorInsightsPage() {
  const { lang, t } = useI18n();
  const [data, setData] = useState<AggregateInsights | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api
      .getAggregateInsights()
      .then(setData)
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <PageSkeleton />;
  if (!data) return null;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-[#0F2942]">{t.counsellor.insightsPage.title}</h1>
          <p className="mt-1 text-sm text-slate-600">{t.counsellor.insightsPage.subtitle}</p>
        </div>
        <Badge tone="teal">
          <ShieldCheck className="h-3.5 w-3.5" />
          Min Cohort ≥ {data.min_cohort_threshold}
        </Badge>
      </div>

      <div className="rounded-xl border border-teal-200 bg-teal-50/50 p-4 text-xs sm:text-sm text-slate-700 flex flex-wrap items-center justify-between gap-2">
        <span>{lang === 'hi' ? data.privacy_note_hi : data.privacy_note_en}</span>
        <span className="font-semibold text-[#0F2942]">
          {t.counsellor.insightsPage.suppressedNote} {data.suppressed_cohorts_count}
        </span>
      </div>

      <div className="grid gap-6 lg:grid-cols-2">
        <Card>
          <CardHeader>
            <h2 className="text-sm font-semibold text-[#0F2942]">{t.counsellor.insightsPage.byDept}</h2>
          </CardHeader>
          <CardContent className="pt-4">
            <div className="h-64 w-full">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={data.by_department} margin={{ top: 10, right: 12, left: -12, bottom: 0 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                  <XAxis dataKey="cohort_label" tick={{ fontSize: 11 }} />
                  <YAxis tick={{ fontSize: 11 }} />
                  <Tooltip />
                  <Legend />
                  <Bar dataKey="avg_attendance_pct" name="Avg Attendance %" fill="#0D9488" radius={[4, 4, 0, 0]} />
                  <Bar dataKey="active_support_requests" name="Active Support Requests" fill="#0F2942" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <h2 className="text-sm font-semibold text-[#0F2942]">{t.counsellor.insightsPage.byYear}</h2>
          </CardHeader>
          <CardContent className="pt-4">
            <div className="h-64 w-full">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={data.by_academic_year} margin={{ top: 10, right: 12, left: -12, bottom: 0 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                  <XAxis dataKey="cohort_label" tick={{ fontSize: 11 }} />
                  <YAxis tick={{ fontSize: 11 }} />
                  <Tooltip />
                  <Legend />
                  <Bar dataKey="avg_attendance_pct" name="Avg Attendance %" fill="#1B4965" radius={[4, 4, 0, 0]} />
                  <Bar dataKey="active_support_requests" name="Active Support Requests" fill="#D97706" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
