import React, { useEffect, useState } from 'react';
import { ArrowRight, Compass, PlusCircle, ShieldCheck } from 'lucide-react';
import { Link } from 'react-router-dom';
import { Badge } from '../../components/ui/Badge';
import { Button } from '../../components/ui/Button';
import { Card, CardContent } from '../../components/ui/Card';
import { PageSkeleton } from '../../components/ui/Skeleton';
import { useI18n } from '../../i18n/I18nContext';
import { api } from '../../services/api';
import type { SupportRequest } from '../../types';

export function StudentCasesPage() {
  const { t } = useI18n();
  const [cases, setCases] = useState<SupportRequest[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api
      .listMySupportRequests()
      .then(setCases)
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <PageSkeleton />;

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h1 className="text-2xl font-bold text-[#0F2942]">{t.cases.title}</h1>
          <p className="mt-1 text-sm text-slate-600">{t.cases.subtitle}</p>
        </div>
        <Link to="/student/support">
          <Button variant="primary">
            <PlusCircle className="h-4 w-4" />
            {t.studentDashboard.requestSupportBtn}
          </Button>
        </Link>
      </div>

      {cases.length === 0 ? (
        <Card>
          <CardContent className="p-8 sm:p-10 text-center space-y-4 max-w-lg mx-auto">
            <div className="mx-auto flex h-12 w-12 items-center justify-center rounded-full bg-teal-50 text-teal-700">
              <Compass className="h-6 w-6" />
            </div>
            <h2 className="text-lg font-bold text-[#0F2942]">{t.cases.emptyTitle}</h2>
            <p className="text-sm text-slate-600">{t.cases.emptyDesc}</p>
            <Link to="/student/support" className="inline-block">
              <Button variant="secondary">{t.studentDashboard.requestSupportBtn}</Button>
            </Link>
          </CardContent>
        </Card>
      ) : (
        <div className="grid gap-4">
          {cases.map((c) => (
            <Card key={c.id} className="hover:border-teal-300 transition-colors">
              <CardContent className="p-5 flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
                <div className="space-y-2">
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="font-mono text-sm font-bold text-[#0F2942]">{c.case_number}</span>
                    <Badge tone={c.status === 'closed' ? 'neutral' : 'teal'}>
                      {t.cases.statuses[c.status]}
                    </Badge>
                    {c.priority !== 'standard' && (
                      <Badge tone={c.priority === 'urgent_human_review' ? 'red' : 'amber'}>
                        {t.cases.priorities[c.priority]}
                      </Badge>
                    )}
                    {c.servicenow_number && (
                      <Badge tone="navy">
                        <ShieldCheck className="h-3 w-3" />
                        {c.servicenow_number}
                      </Badge>
                    )}
                  </div>
                  <p className="text-sm text-slate-800 line-clamp-2">{c.student_approved_summary}</p>
                  <p className="text-xs text-slate-500">
                    {t.cases.assignedAdviser}:{' '}
                    <strong>{c.assigned_adviser_name || t.cases.unassigned}</strong> •{' '}
                    {new Date(c.created_at).toLocaleDateString()}
                  </p>
                </div>
                <Link to={`/student/cases/${c.id}`} className="shrink-0">
                  <Button variant="outline" size="sm">
                    {t.common.viewDetails}
                    <ArrowRight className="h-4 w-4" />
                  </Button>
                </Link>
              </CardContent>
            </Card>
          ))}
        </div>
      )}
    </div>
  );
}
