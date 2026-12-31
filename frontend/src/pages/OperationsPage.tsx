import { useCallback, useEffect, useState } from 'react';
import { BellRing, Building2, Clock, Copy, Download } from 'lucide-react';
import { apiFetch, getToken } from '../lib/api';
import { AutomationRulesPanel } from '../components/AutomationRulesPanel';
import { OrganizationAdminPanel } from '../components/OrganizationAdminPanel';

const API_BASE = import.meta.env.VITE_API_BASE_URL ?? 'http://localhost:8000/api/v1';

interface OverdueApp {
  application_id: string;
  job_id: string;
  status: string;
  hours_in_stage: number;
  sla_threshold_hours: number;
}

interface SlaReport {
  review_sla_hours: number;
  stage_sla_hours: number;
  overdue_count: number;
  average_days_in_active_pipeline: number | null;
  stage_overdue_counts: Record<string, number>;
  overdue_applications: OverdueApp[];
}

interface OrgOverview {
  organization_id: string;
  name: string;
  active_members: number;
  open_jobs: number;
  draft_jobs: number;
  total_applications: number;
  scheduled_interviews: number;
  audit_events: number;
}

interface JobSummary {
  id: string;
  title: string;
  status: string;
}

export function OperationsPage() {
  const [reviewHours, setReviewHours] = useState(48);
  const [stageHours, setStageHours] = useState(120);
  const [sla, setSla] = useState<SlaReport | null>(null);
  const [overview, setOverview] = useState<OrgOverview | null>(null);
  const [jobs, setJobs] = useState<JobSummary[]>([]);
  const [loading, setLoading] = useState(true);
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const loadData = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [slaRes, orgsRes, jobsRes] = await Promise.all([
        apiFetch<SlaReport>(
          `/analytics/sla?review_sla_hours=${reviewHours}&stage_sla_hours=${stageHours}`,
        ),
        apiFetch<Array<{ id: string; name: string }>>('/organizations'),
        apiFetch<JobSummary[] | { items: JobSummary[] }>('/jobs'),
      ]);
      setSla(slaRes);
      setJobs(Array.isArray(jobsRes) ? jobsRes : jobsRes.items || []);
      if (orgsRes.length > 0) {
        const ov = await apiFetch<OrgOverview>(`/organizations/${orgsRes[0].id}/overview`);
        setOverview(ov);
      }
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : 'Unable to load operations data');
    } finally {
      setLoading(false);
    }
  }, [reviewHours, stageHours]);

  useEffect(() => {
    loadData();
  }, [loadData]);

  const handleNotifyBreaches = async () => {
    setMessage(null);
    setError(null);
    try {
      const res = await apiFetch<{ overdue_count: number; notifications_sent: number }>(
        `/analytics/sla/notify-breaches?review_sla_hours=${reviewHours}&stage_sla_hours=${stageHours}`,
        { method: 'POST' },
      );
      setMessage(
        `Processed ${res.overdue_count} overdue applications (${res.notifications_sent} alert notifications evaluated).`,
      );
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : 'Unable to trigger SLA notifications');
    }
  };

  const handleDuplicateJob = async (jobId: string) => {
    setMessage(null);
    setError(null);
    try {
      const copy = await apiFetch<JobSummary>(`/jobs/${jobId}/duplicate`, { method: 'POST' });
      setMessage(`Created draft copy: ${copy.title}`);
      await loadData();
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : 'Unable to duplicate job');
    }
  };

  const handleDownloadCsv = async (path: string, filename: string) => {
    setError(null);
    try {
      const token = getToken();
      const res = await fetch(`${API_BASE}${path}`, {
        headers: token ? { Authorization: `Bearer ${token}` } : {},
        credentials: 'include',
      });
      if (!res.ok) throw new Error(`Export failed (${res.status})`);
      const blob = await res.blob();
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = filename;
      document.body.appendChild(a);
      a.click();
      a.remove();
      URL.revokeObjectURL(url);
      setMessage(`Exported ${filename}`);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : 'Export failed');
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Recruitment Operations & SLA</h1>
          <p className="mt-1 text-sm text-slate-600">
            Monitor stage SLA thresholds, send deduplicated breach alerts, manage job templates, and export reports.
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          <button
            type="button"
            onClick={() => handleDownloadCsv('/analytics/export/applications.csv', 'hireflow_applications.csv')}
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-50"
          >
            <Download className="h-4 w-4" aria-hidden="true" />
            Applications CSV
          </button>
          <button
            type="button"
            onClick={() => handleDownloadCsv('/analytics/export/interviews.csv', 'hireflow_interviews.csv')}
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-50"
          >
            <Download className="h-4 w-4" aria-hidden="true" />
            Interviews CSV
          </button>
        </div>
      </div>

      {error && (
        <div role="alert" className="rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">
          {error}
        </div>
      )}
      {message && (
        <div role="status" className="rounded-lg border border-emerald-200 bg-emerald-50 px-4 py-3 text-sm text-emerald-800">
          {message}
        </div>
      )}

      {overview && (
        <section aria-label="Organization overview" className="rounded-xl border border-slate-200 bg-white p-5">
          <h2 className="flex items-center gap-2 text-lg font-semibold text-slate-900">
            <Building2 className="h-5 w-5 text-brand-600" aria-hidden="true" />
            {overview.name} Overview
          </h2>
          <div className="mt-4 grid gap-3 sm:grid-cols-3 lg:grid-cols-6">
            <div className="rounded-lg bg-slate-50 p-3">
              <div className="text-xs text-slate-500">Members</div>
              <div className="text-lg font-bold text-slate-900">{overview.active_members}</div>
            </div>
            <div className="rounded-lg bg-slate-50 p-3">
              <div className="text-xs text-slate-500">Open Jobs</div>
              <div className="text-lg font-bold text-slate-900">{overview.open_jobs}</div>
            </div>
            <div className="rounded-lg bg-slate-50 p-3">
              <div className="text-xs text-slate-500">Draft Jobs</div>
              <div className="text-lg font-bold text-slate-900">{overview.draft_jobs}</div>
            </div>
            <div className="rounded-lg bg-slate-50 p-3">
              <div className="text-xs text-slate-500">Applications</div>
              <div className="text-lg font-bold text-slate-900">{overview.total_applications}</div>
            </div>
            <div className="rounded-lg bg-slate-50 p-3">
              <div className="text-xs text-slate-500">Interviews</div>
              <div className="text-lg font-bold text-slate-900">{overview.scheduled_interviews}</div>
            </div>
            <div className="rounded-lg bg-slate-50 p-3">
              <div className="text-xs text-slate-500">Audit Events</div>
              <div className="text-lg font-bold text-slate-900">{overview.audit_events}</div>
            </div>
          </div>
        </section>
      )}

      <section aria-label="SLA monitoring" className="rounded-xl border border-slate-200 bg-white p-5">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <h2 className="flex items-center gap-2 text-lg font-semibold text-slate-900">
            <Clock className="h-5 w-5 text-brand-600" aria-hidden="true" />
            SLA Monitoring
          </h2>
          <div className="flex flex-wrap items-end gap-3">
            <label className="text-xs font-medium text-slate-600">
              Review SLA (hrs)
              <input
                type="number"
                min={1}
                max={720}
                value={reviewHours}
                onChange={(e) => setReviewHours(Number(e.target.value) || 48)}
                className="ml-2 w-20 rounded border border-slate-300 px-2 py-1 text-sm"
              />
            </label>
            <label className="text-xs font-medium text-slate-600">
              Stage SLA (hrs)
              <input
                type="number"
                min={1}
                max={1440}
                value={stageHours}
                onChange={(e) => setStageHours(Number(e.target.value) || 120)}
                className="ml-2 w-20 rounded border border-slate-300 px-2 py-1 text-sm"
              />
            </label>
            <button
              type="button"
              onClick={handleNotifyBreaches}
              className="inline-flex items-center gap-1.5 rounded-lg bg-brand-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-brand-700"
            >
              <BellRing className="h-4 w-4" aria-hidden="true" />
              Send SLA Alerts
            </button>
          </div>
        </div>

        {loading ? (
          <div className="mt-4 h-24 animate-pulse rounded bg-slate-100" role="status">
            <span className="sr-only">Loading SLA report...</span>
          </div>
        ) : (
          sla && (
            <div className="mt-4 space-y-3">
              <p className="text-sm text-slate-700">
                Overdue applications: <span className="font-semibold text-amber-800">{sla.overdue_count}</span> · Average
                time in active pipeline:{' '}
                <span className="font-semibold">
                  {sla.average_days_in_active_pipeline !== null ? `${sla.average_days_in_active_pipeline} days` : 'N/A'}
                </span>
              </p>
              {sla.overdue_applications.length === 0 ? (
                <p className="text-sm text-emerald-700">All active applications are within SLA thresholds.</p>
              ) : (
                <ul className="divide-y divide-slate-100 text-sm">
                  {sla.overdue_applications.map((item) => (
                    <li key={item.application_id} className="flex flex-wrap items-center justify-between py-2">
                      <span className="font-mono text-xs text-slate-700">{item.application_id}</span>
                      <span className="capitalize text-slate-600">{item.status}</span>
                      <span className="font-semibold text-amber-800">
                        {item.hours_in_stage}h / {item.sla_threshold_hours}h
                      </span>
                    </li>
                  ))}
                </ul>
              )}
            </div>
          )
        )}
      </section>

      {overview && (
        <>
          <AutomationRulesPanel orgId={overview.organization_id} />
          <OrganizationAdminPanel orgId={overview.organization_id} />
        </>
      )}

      <section aria-label="Job templates" className="rounded-xl border border-slate-200 bg-white p-5">
        <h2 className="text-lg font-semibold text-slate-900">Job Templates & Duplication</h2>
        {jobs.length === 0 ? (
          <p className="mt-2 text-sm text-slate-600">No jobs yet.</p>
        ) : (
          <ul className="mt-3 divide-y divide-slate-100">
            {jobs.map((job) => (
              <li key={job.id} className="flex flex-wrap items-center justify-between gap-2 py-2.5 text-sm">
                <div>
                  <span className="font-medium text-slate-900">{job.title}</span>
                  <span className="ml-2 rounded-full bg-slate-100 px-2 py-0.5 text-xs capitalize text-slate-600">
                    {job.status}
                  </span>
                </div>
                <button
                  type="button"
                  onClick={() => handleDuplicateJob(job.id)}
                  className="inline-flex items-center gap-1 rounded-lg border border-slate-300 px-2.5 py-1 text-xs font-medium text-slate-700 hover:bg-slate-50"
                >
                  <Copy className="h-3.5 w-3.5" aria-hidden="true" />
                  Duplicate as draft
                </button>
              </li>
            ))}
          </ul>
        )}
      </section>
    </div>
  );
}
