import { Link } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import { apiFetch, type AuthUser } from '../lib/api';

interface DashboardMetrics {
  open_jobs: number;
  total_applications: number;
  shortlisted: number;
  scheduled_interviews: number;
  hires: number;
}

export function DashboardPage() {
  const rawUser = localStorage.getItem('hireflow_user');
  const user: AuthUser | null = rawUser ? JSON.parse(rawUser) : null;

  const isStaff = user && user.role !== 'candidate';
  const metrics = useQuery({
    queryKey: ['dashboard-metrics'],
    queryFn: () => apiFetch<DashboardMetrics>('/analytics/dashboard'),
    enabled: Boolean(isStaff),
  });

  if (!user) {
    return (
      <div className="rounded-xl border border-slate-200 bg-white p-6 text-sm text-slate-600">
        Please sign in to view your dashboard.
      </div>
    );
  }

  return (
    <section aria-labelledby="dash-heading">
      <h1 id="dash-heading" className="text-2xl font-bold text-slate-900">
        Welcome, {user.full_name}
      </h1>
      <p className="mt-1 text-sm text-slate-600 capitalize">Role: {user.role.replace('_', ' ')}</p>

      {isStaff && metrics.data && (
        <>
          <div className="mt-6 grid gap-4 sm:grid-cols-2 lg:grid-cols-5">
            {[
              ['Open Jobs', metrics.data.open_jobs],
              ['Applications', metrics.data.total_applications],
              ['Shortlisted', metrics.data.shortlisted],
              ['Interviews', metrics.data.scheduled_interviews],
              ['Hires', metrics.data.hires],
            ].map(([label, val]) => (
              <div key={String(label)} className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
                <div className="text-xs font-medium text-slate-500">{label}</div>
                <div className="mt-1 text-2xl font-bold text-slate-900">{val}</div>
              </div>
            ))}
          </div>
          <div className="mt-6 flex flex-wrap gap-3">
            <Link
              to="/analytics"
              className="rounded-lg bg-brand-600 px-4 py-2 text-sm font-semibold text-white hover:bg-brand-700"
            >
              Open Analytics Dashboard
            </Link>
            <Link
              to="/jobs"
              className="rounded-lg border border-slate-300 bg-white px-4 py-2 text-sm font-semibold text-slate-700 hover:bg-slate-50"
            >
              Browse Jobs
            </Link>
          </div>
        </>
      )}

      {!isStaff && (
        <div className="mt-6 rounded-xl border border-slate-200 bg-white p-5 text-sm text-slate-600">
          Browse published jobs, upload your PDF/DOCX resume, review parsed skills, and track application progress.
          <div className="mt-4 flex flex-wrap gap-3">
            <Link
              to="/applications"
              className="rounded-lg bg-brand-600 px-4 py-2 text-sm font-semibold text-white hover:bg-brand-700"
            >
              View My Applications
            </Link>
            <Link
              to="/jobs"
              className="rounded-lg border border-slate-300 bg-white px-4 py-2 text-sm font-semibold text-slate-700 hover:bg-slate-50"
            >
              Browse Open Roles
            </Link>
          </div>
        </div>
      )}
    </section>
  );
}
