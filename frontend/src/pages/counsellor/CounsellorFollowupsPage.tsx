import React, { useEffect, useState } from 'react';
import { CalendarClock, CheckCircle2 } from 'lucide-react';
import { Link } from 'react-router-dom';
import { Badge } from '../../components/ui/Badge';
import { Button } from '../../components/ui/Button';
import { Card, CardContent } from '../../components/ui/Card';
import { PageSkeleton } from '../../components/ui/Skeleton';
import { useToast } from '../../components/ui/ToastContext';
import { useI18n } from '../../i18n/I18nContext';
import { api } from '../../services/api';
import type { CounsellorFollowUpRow } from '../../types';

export function CounsellorFollowupsPage() {
  const { t } = useI18n();
  const { showToast } = useToast();
  const [items, setItems] = useState<CounsellorFollowUpRow[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api
      .listCounsellorFollowups()
      .then(setItems)
      .finally(() => setLoading(false));
  }, []);

  const markCompleted = async (id: number) => {
    try {
      await api.updateCounsellorFollowup(id, 'completed');
      setItems((prev) => prev.map((x) => (x.id === id ? { ...x, status: 'completed' } : x)));
      showToast('Follow-up marked completed.', 'success');
    } catch {
      showToast(t.common.errorGeneric, 'error');
    }
  };

  if (loading) return <PageSkeleton />;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-[#0F2942]">{t.counsellor.followupsPage.title}</h1>
        <p className="mt-1 text-sm text-slate-600">{t.counsellor.followupsPage.subtitle}</p>
      </div>

      {items.length === 0 ? (
        <Card>
          <CardContent className="p-8 text-center text-sm text-slate-600">
            {t.counsellor.followupsPage.empty}
          </CardContent>
        </Card>
      ) : (
        <div className="grid gap-3">
          {items.map((fu) => (
            <Card key={fu.id}>
              <CardContent className="p-4 flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
                <div className="space-y-1">
                  <div className="flex flex-wrap items-center gap-2">
                    <CalendarClock className="h-4 w-4 text-teal-700" />
                    <Link
                      to={`/counsellor/cases/${fu.support_request_id}`}
                      className="font-mono text-xs font-bold text-[#0F2942] hover:underline"
                    >
                      {fu.case_number}
                    </Link>
                    <Badge tone="navy">{fu.reminder_type.replace('_', '-')}</Badge>
                    <Badge tone={fu.status === 'completed' ? 'green' : 'amber'}>{fu.status}</Badge>
                  </div>
                  <p className="text-sm font-medium text-slate-900">
                    {fu.student_name} ({fu.student_code})
                  </p>
                  <p className="text-xs text-slate-600">
                    Due: {new Date(fu.due_at).toLocaleDateString()} {fu.note ? `• ${fu.note}` : ''}
                  </p>
                </div>

                {fu.status !== 'completed' && (
                  <Button variant="outline" size="sm" onClick={() => markCompleted(fu.id)}>
                    <CheckCircle2 className="h-4 w-4 text-emerald-700" />
                    {t.counsellor.followupsPage.completeBtn}
                  </Button>
                )}
              </CardContent>
            </Card>
          ))}
        </div>
      )}
    </div>
  );
}
