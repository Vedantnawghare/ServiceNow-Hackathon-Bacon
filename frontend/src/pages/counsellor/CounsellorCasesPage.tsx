import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { Badge } from '../../components/ui/Badge';
import { Button } from '../../components/ui/Button';
import { Card, CardContent } from '../../components/ui/Card';
import { PageSkeleton } from '../../components/ui/Skeleton';
import { VoiceTextField } from '../../components/ui/VoiceControls';
import { useI18n } from '../../i18n/I18nContext';
import { api } from '../../services/api';
import type { CounsellorCaseSummary, Department } from '../../types';

export function CounsellorCasesPage() {
  const { t } = useI18n();
  const [cases, setCases] = useState<CounsellorCaseSummary[]>([]);
  const [departments, setDepartments] = useState<Department[]>([]);
  const [loading, setLoading] = useState(true);

  const [search, setSearch] = useState('');
  const [statusFilter, setStatusFilter] = useState('all');
  const [priorityFilter, setPriorityFilter] = useState('all');
  const [deptFilter, setDeptFilter] = useState('all');

  const fetchCases = () => {
    api
      .listCounsellorCases({
        status: statusFilter,
        priority: priorityFilter,
        department_id: deptFilter,
        search,
      })
      .then(setCases)
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    api.getDepartments().then(setDepartments).catch(() => {});
  }, []);

  useEffect(() => {
    fetchCases();
  }, [statusFilter, priorityFilter, deptFilter, search]);

  if (loading) return <PageSkeleton />;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-[#0F2942]">{t.nav.caseQueue}</h1>
        <p className="mt-1 text-sm text-slate-600">{t.counsellor.subtitle}</p>
      </div>

      {/* Filters & Voice-enabled Search */}
      <Card>
        <CardContent className="p-4 grid gap-3 md:grid-cols-4">
          <div className="md:col-span-2">
            <VoiceTextField
              value={search}
              onChange={setSearch}
              placeholder={t.counsellor.table.searchPlaceholder}
              ariaLabel={t.common.search}
            />
          </div>
          <select
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
            aria-label={t.counsellor.table.status}
            className="min-h-[42px] rounded-lg border border-slate-300 bg-white px-3 text-sm text-slate-800"
          >
            <option value="all">{t.common.all} — {t.counsellor.table.status}</option>
            {Object.entries(t.cases.statuses).map(([key, label]) => (
              <option key={key} value={key}>
                {label}
              </option>
            ))}
          </select>
          <select
            value={priorityFilter}
            onChange={(e) => setPriorityFilter(e.target.value)}
            aria-label={t.counsellor.table.priority}
            className="min-h-[42px] rounded-lg border border-slate-300 bg-white px-3 text-sm text-slate-800"
          >
            <option value="all">{t.common.all} — {t.counsellor.table.priority}</option>
            {Object.entries(t.cases.priorities).map(([key, label]) => (
              <option key={key} value={key}>
                {label}
              </option>
            ))}
          </select>
          {departments.length > 0 && (
            <select
              value={deptFilter}
              onChange={(e) => setDeptFilter(e.target.value)}
              aria-label={t.counsellor.table.department}
              className="min-h-[42px] rounded-lg border border-slate-300 bg-white px-3 text-sm text-slate-800 md:col-span-2"
            >
              <option value="all">{t.common.all} — {t.counsellor.table.department}</option>
              {departments.map((d) => (
                <option key={d.id} value={d.id}>
                  {d.name}
                </option>
              ))}
            </select>
          )}
        </CardContent>
      </Card>

      {cases.length === 0 ? (
        <Card>
          <CardContent className="p-8 text-center text-sm text-slate-600">
            {t.counsellor.table.noCases}
          </CardContent>
        </Card>
      ) : (
        <Card>
          <CardContent className="p-0">
            <div className="hidden lg:block overflow-x-auto">
              <table className="w-full text-left text-sm">
                <thead className="border-b border-slate-200 bg-slate-50 text-xs font-semibold text-slate-600">
                  <tr>
                    <th className="px-4 py-3">{t.counsellor.table.caseId}</th>
                    <th className="px-4 py-3">{t.counsellor.table.student}</th>
                    <th className="px-4 py-3">{t.counsellor.table.department}</th>
                    <th className="px-4 py-3">{t.counsellor.table.date}</th>
                    <th className="px-4 py-3">{t.counsellor.table.category}</th>
                    <th className="px-4 py-3">{t.counsellor.table.priority}</th>
                    <th className="px-4 py-3">{t.counsellor.table.status}</th>
                    <th className="px-4 py-3 text-right">{t.counsellor.table.action}</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {cases.map((c) => (
                    <tr key={c.id} className="hover:bg-slate-50">
                      <td className="px-4 py-3 font-mono text-xs font-semibold text-[#0F2942]">
                        {c.case_number}
                      </td>
                      <td className="px-4 py-3">
                        <p className="font-medium text-slate-900">{c.student_name}</p>
                        <p className="text-xs text-slate-500">{c.student_code}</p>
                      </td>
                      <td className="px-4 py-3 text-slate-700">{c.department_name}</td>
                      <td className="px-4 py-3 text-xs text-slate-600">
                        {new Date(c.created_at).toLocaleDateString()}
                      </td>
                      <td className="px-4 py-3 text-xs text-slate-700">
                        {t.supportForm.categories[c.category as keyof typeof t.supportForm.categories] ||
                          c.category}
                      </td>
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

            {/* Mobile & Tablet Cards */}
            <div className="divide-y divide-slate-100 lg:hidden">
              {cases.map((c) => (
                <div key={c.id} className="p-4 space-y-2.5">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <span className="font-mono text-xs font-bold text-[#0F2942]">{c.case_number}</span>
                    <div className="flex gap-1.5">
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
                      <Badge tone={c.status === 'closed' ? 'neutral' : 'teal'}>
                        {t.cases.statuses[c.status]}
                      </Badge>
                    </div>
                  </div>
                  <p className="text-sm font-semibold text-slate-900">
                    {c.student_name} • {c.student_code}
                  </p>
                  <p className="text-xs text-slate-600">
                    {c.department_name} • {new Date(c.created_at).toLocaleDateString()}
                  </p>
                  <div className="pt-1">
                    <Link to={`/counsellor/cases/${c.id}`}>
                      <Button variant="outline" size="sm" className="w-full">
                        {t.counsellor.table.openCase}
                      </Button>
                    </Link>
                  </div>
                </div>
              ))}
            </div>
          </CardContent>
        </Card>
      )}
    </div>
  );
}
