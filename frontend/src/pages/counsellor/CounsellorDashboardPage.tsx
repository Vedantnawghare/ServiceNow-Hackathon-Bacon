import React, { useEffect, useState } from 'react';
import {
  ArrowRight,
  CalendarClock,
  CheckCircle2,
  ClipboardList,
  Inbox,
  ShieldCheck,
  UserCheck,
} from 'lucide-react';
import { Link } from 'react-router-dom';
import { Badge } from '../../components/ui/Badge';
import { Button } from '../../components/ui/Button';
import { Card, CardContent, CardHeader } from '../../components/ui/Card';
import { PageSkeleton } from '../../components/ui/Skeleton';
import { useI18n } from '../../i18n/I18nContext';
import { api } from '../../services/api';
import type { CounsellorDashboard } from '../../types';

export function CounsellorDashboardPage() {
  const { t } = useI18n();
  const [data, setData] = useState<CounsellorDashboard | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api
      .getCounsellorDashboard()
      .then(setData)
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <PageSkeleton />;
  if (!data) return null;

  const statCards = [
    { label: t.counsellor.stats.assigned, value: data.stats.assigned_cases, icon: ClipboardList },
    { label: t.counsellor.stats.newRequests, value: data.stats.new_requests, icon: Inbox },
    { label: t.counsellor.stats.awaitingContact, value: data.stats.awaiting_contact, icon: UserCheck },
    { label: t.counsellor.stats.followupsDue, value: data.stats.followups_due, icon: CalendarClock },
    { label: t.counsellor.stats.completed, value: data.stats.completed_requests, icon: CheckCircle2 },
  ];

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h1 className="text-2xl font-bold text-[#0F2942]">{t.counsellor.title}</h1>
          <p className="mt-1 text-sm text-slate-600">{t.counsellor.subtitle}</p>
        </div>
        <Badge tone={data.is_available ? 'green' : 'amber'}>
          <ShieldCheck className="h-3.5 w-3.5" />
          {data.adviser_name} • {data.is_available ? t.counsellor.availableBadge : t.counsellor.unavailableBadge}
        </Badge>
      </div>

      {/* 5 Summary Cards */}
      <div className="grid gap-3 grid-cols-2 sm:grid-cols-3 lg:grid-cols-5">
        {statCards.map((sc) => {
          const Icon = sc.icon;
          return (
            <Card key={sc.label}>
              <CardContent className="p-4 space-y-1.5">
                <div className="flex items-center justify-between text-slate-500">
                  <span className="text-xs font-medium">{sc.label}</span>
                  <Icon className="h-4 w-4 text-teal-700" />
                </div>
                <p className="text-2xl font-bold text-[#0F2942]">{sc.value}</p>
              </CardContent>
            </Card>
          );
        })}
      </div>

      {/* Recent Case Queue */}
      <Card>
        <CardHeader className="flex items-center justify-between">
          <h2 className="text-base font-semibold text-[#0F2942]">{t.nav.caseQueue}</h2>
          <Link to="/counsellor/cases">
            <Button variant="outline" size="sm">
              {t.common.viewDetails}
              <ArrowRight className="h-3.5 w-3.5" />
            </Button>
          </Link>
        </CardHeader>
        <CardContent className="p-0">
          <div className="hidden md:block overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="border-b border-slate-200 bg-slate-50 text-xs font-semibold text-slate-600">
                <tr>
                  <th className="px-4 py-3">{t.counsellor.table.caseId}</th>
                  <th className="px-4 py-3">{t.counsellor.table.student}</th>
                  <th className="px-4 py-3">{t.counsellor.table.department}</th>
                  <th className="px-4 py-3">{t.counsellor.table.priority}</th>
                  <th className="px-4 py-3">{t.counsellor.table.status}</th>
                  <th className="px-4 py-3 text-right">{t.counsellor.table.action}</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {data.recent_cases.map((c) => (
                  <tr key={c.id} className="hover:bg-slate-50">
                    <td className="px-4 py-3 font-mono text-xs font-semibold text-[#0F2942]">{c.case_number}</td>
                    <td className="px-4 py-3">
                      <p className="font-medium text-slate-900">{c.student_name}</p>
                      <p className="text-xs text-slate-500">{c.student_code}</p>
                    </td>
                    <td className="px-4 py-3 text-slate-700">{c.department_name}</td>
                    <td className="px-4 py-3">
                      <Badge
                        tone={
                          c.priority === 'urgent_human_review'
                            ? 'red'
                            : c.priority === 'elevated'
                            ? 'amber'
                            : 'neutral'
                        }
                      >
                        {t.cases.priorities[c.priority]}
                      </Badge>
                    </td>
                    <td className="px-4 py-3">
                      <Badge tone={c.status === 'closed' ? 'neutral' : 'teal'}>
                        {t.cases.statuses[c.status]}
                      </Badge>
                    </td>
                    <td className="px-4 py-3 text-right">
                      <Link to={`/counsellor/cases/${c.id}`}>
                        <Button variant="outline" size="sm">
                          {t.counsellor.table.openCase}
                        </Button>
                      </Link>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          {/* Mobile Card List */}
          <div className="divide-y divide-slate-100 md:hidden">
            {data.recent_cases.map((c) => (
              <div key={c.id} className="p-4 space-y-2">
                <div className="flex items-center justify-between">
                  <span className="font-mono text-xs font-bold text-[#0F2942]">{c.case_number}</span>
                  <Badge tone={c.status === 'closed' ? 'neutral' : 'teal'}>
                    {t.cases.statuses[c.status]}
                  </Badge>
                </div>
                <p className="text-sm font-semibold text-slate-900">
                  {c.student_name} ({c.student_code})
                </p>
                <div className="flex items-center justify-between pt-1">
                  <span className="text-xs text-slate-500">{c.department_name}</span>
                  <Link to={`/counsellor/cases/${c.id}`}>
                    <Button variant="outline" size="sm">
                      {t.counsellor.table.openCase}
                    </Button>
                  </Link>
                </div>
              </div>
            ))}
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
