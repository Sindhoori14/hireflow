import { useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { Download } from 'lucide-react';
import { apiFetch, getToken, type AuthUser } from '../lib/api';

const API_BASE = import.meta.env.VITE_API_BASE_URL ?? 'http://localhost:8000/api/v1';

interface DashboardMetrics {
  open_jobs: number;
  total_applications: number;
  shortlisted: number;
  scheduled_interviews: number;
  hires: number;
}

interface FunnelResponse {
  stages: Record<string, number>;
  total: number;
}

interface TimeToHireResponse {
  average_days: number | null;
  hired_count: number;
}

function getCurrentUser(): AuthUser | null {
  try {
    const raw = localStorage.getItem('hireflow_user');
    return raw ? (JSON.parse(raw) as AuthUser) : null;
  } catch {
    return null;
  }
}

export function AnalyticsDashboardPage() {
  const user = getCurrentUser();
  const isStaff = Boolean(user && user.role !== 'candidate');
  const canExport = Boolean(user && (user.role === 'admin' || user.role === 'recruiter'));
  const [exportError, setExportError] = useState<string | null>(null);

  const dashboardQuery = useQuery({
    queryKey: ['analytics-dashboard'],
    queryFn: () => apiFetch<DashboardMetrics>('/analytics/dashboard'),
    enabled: isStaff,
  });

  const funnelQuery = useQuery({
    queryKey: ['analytics-funnel'],
    queryFn: () => apiFetch<FunnelResponse>('/analytics/funnel'),
    enabled: isStaff,
  });

  const tthQuery = useQuery({
    queryKey: ['analytics-time-to-hire'],
    queryFn: () => apiFetch<TimeToHireResponse>('/analytics/time-to-hire'),
    enabled: isStaff,
  });

  const handleExportCsv = async () => {
    setExportError(null);
    try {
      const token = getToken();
      const res = await fetch(`${API_BASE}/analytics/export/applications.csv`, {
        headers: token ? { Authorization: `Bearer ${token}` } : {},
      });
      if (!res.ok) {
        throw new Error(`Export failed (${res.status})`);
      }
      const blob = await res.blob();
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = 'hireflow_applications.csv';
      a.click();
      URL.revokeObjectURL(url);
    } catch (err) {
      setExportError(err instanceof Error ? err.message : 'Unable to export CSV');
    }
  };

  if (!user || !isStaff) {
    return (
      <div className="rounded-xl border border-amber-200 bg-amber-50 p-6 text-sm text-amber-800" role="alert">
        Recruiter, hiring manager, or admin access is required to view recruitment analytics.
      </div>
    );
  }

  const isLoading = dashboardQuery.isLoading || funnelQuery.isLoading || tthQuery.isLoading;
  const hasError = dashboardQuery.isError || funnelQuery.isError || tthQuery.isError;

  const funnelEntries = funnelQuery.data
    ? Object.entries(funnelQuery.data.stages).map(([stage, count]) => ({
        stage: stage.charAt(0).toUpperCase() + stage.slice(1),
        count,
        pct:
          funnelQuery.data.total > 0
            ? Math.round((count / funnelQuery.data.total) * 1000) / 10
            : 0,
      }))
    : [];

  const totalApps = dashboardQuery.data?.total_applications ?? 0;
  const hires = dashboardQuery.data?.hires ?? 0;
  const conversionPct = totalApps > 0 ? ((hires / totalApps) * 100).toFixed(1) : '0.0';

  return (
    <section aria-labelledby="analytics-heading">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 id="analytics-heading" className="text-2xl font-bold text-slate-900">
            Recruitment Analytics
          </h1>
          <p className="mt-1 text-sm text-slate-600">
            Live funnel counts, interview activity, and time-to-hire metrics for your organization.
          </p>
        </div>
        {canExport && (
          <button
            type="button"
            onClick={handleExportCsv}
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-4 py-2 text-sm font-semibold text-slate-700 hover:bg-slate-50"
          >
            <Download className="h-4 w-4" aria-hidden="true" />
            Export CSV
          </button>
        )}
      </div>

      {exportError && (
        <div className="mt-4 rounded-lg border border-red-200 bg-red-50 p-3 text-sm text-red-700" role="alert">
          {exportError}
        </div>
      )}

      {isLoading && (
        <div className="mt-6 grid gap-4 sm:grid-cols-2 lg:grid-cols-4" role="status">
          {[1, 2, 3, 4].map((i) => (
            <div key={i} className="h-24 animate-pulse rounded-xl border border-slate-200 bg-white" />
          ))}
        </div>
      )}

      {hasError && (
        <div className="mt-6 rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-700" role="alert">
          Unable to load analytics metrics. Please verify the API is running and try again.
        </div>
      )}

      {!isLoading && !hasError && dashboardQuery.data && (
        <>
          <div className="mt-6 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
              <div className="text-xs font-medium text-slate-500">Total Applications</div>
              <div className="mt-1 text-2xl font-bold text-slate-900">
                {dashboardQuery.data.total_applications}
              </div>
            </div>
            <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
              <div className="text-xs font-medium text-slate-500">Scheduled Interviews</div>
              <div className="mt-1 text-2xl font-bold text-slate-900">
                {dashboardQuery.data.scheduled_interviews}
              </div>
            </div>
            <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
              <div className="text-xs font-medium text-slate-500">Hires (Conversion)</div>
              <div className="mt-1 text-2xl font-bold text-slate-900">
                {hires} <span className="text-sm font-medium text-slate-500">({conversionPct}%)</span>
              </div>
            </div>
            <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
              <div className="text-xs font-medium text-slate-500">Avg Time to Hire</div>
              <div className="mt-1 text-2xl font-bold text-slate-900">
                {tthQuery.data?.average_days !== null && tthQuery.data?.average_days !== undefined
                  ? `${tthQuery.data.average_days} days`
                  : 'N/A'}
              </div>
            </div>
          </div>

          {funnelQuery.data && funnelQuery.data.total === 0 ? (
            <div className="mt-6 rounded-xl border border-dashed border-slate-300 bg-white p-8 text-center text-sm text-slate-600">
              No application funnel data available yet.
            </div>
          ) : (
            <div className="mt-6 grid gap-6 lg:grid-cols-2">
              <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
                <h2 className="text-base font-semibold text-slate-900">Applications by Status</h2>
                <div className="mt-4 h-64 w-full">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={funnelEntries}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                      <XAxis dataKey="stage" tick={{ fontSize: 12 }} />
                      <YAxis allowDecimals={false} tick={{ fontSize: 12 }} />
                      <Tooltip />
                      <Bar dataKey="count" fill="#2563eb" radius={[4, 4, 0, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              </div>

              <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
                <h2 className="text-base font-semibold text-slate-900">Hiring Funnel Breakdown</h2>
                <table className="mt-4 w-full text-left text-sm">
                  <thead>
                    <tr className="border-b border-slate-200 text-xs uppercase text-slate-500">
                      <th className="py-2">Stage</th>
                      <th className="py-2 text-right">Count</th>
                      <th className="py-2 text-right">Share</th>
                    </tr>
                  </thead>
                  <tbody>
                    {funnelEntries.map((row) => (
                      <tr key={row.stage} className="border-b border-slate-100 last:border-0">
                        <td className="py-2 font-medium text-slate-800">{row.stage}</td>
                        <td className="py-2 text-right text-slate-700">{row.count}</td>
                        <td className="py-2 text-right text-slate-500">{row.pct}%</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}

          <p className="mt-4 text-xs text-slate-500">
            Note: Time-series trend charts are omitted because the current backend API exposes snapshot aggregates
            (`/analytics/dashboard`, `/analytics/funnel`, `/analytics/time-to-hire`) rather than daily historical series.
          </p>
        </>
      )}
    </section>
  );
}
