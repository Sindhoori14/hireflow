import { Link } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import { apiFetch, type ApplicationItem, type AuthUser } from '../lib/api';

interface DashboardMetrics {
  open_jobs: number;
  total_applications: number;
  shortlisted: number;
  scheduled_interviews: number;
  hires: number;
}

interface ProfileCompletion {
  completion_percent: number;
  completed_count: number;
  total_checks: number;
  missing_fields: string[];
}

export function DashboardPage() {
  const rawUser = localStorage.getItem('hireflow_user');
  let user: AuthUser | null = null;
  try {
    user = rawUser ? (JSON.parse(rawUser) as AuthUser) : null;
  } catch {
    user = null;
  }

  const isStaff = Boolean(user && user.role !== 'candidate');
  const isCandidate = Boolean(user && user.role === 'candidate');

  const metrics = useQuery({
    queryKey: ['dashboard-metrics'],
    queryFn: () => apiFetch<DashboardMetrics>('/analytics/dashboard'),
    enabled: isStaff,
  });

  const completion = useQuery({
    queryKey: ['profile-completion'],
    queryFn: () => apiFetch<ProfileCompletion>('/candidates/me/completion'),
    enabled: isCandidate,
  });

  const myApps = useQuery({
    queryKey: ['my-applications'],
    queryFn: () => apiFetch<ApplicationItem[]>('/applications/mine'),
    enabled: isCandidate,
  });

  const myInterviews = useQuery({
    queryKey: ['my-interviews'],
    queryFn: () => apiFetch<unknown[]>('/interviews/mine'),
    enabled: Boolean(user),
  });

  const unreadNotes = useQuery({
    queryKey: ['notifications', true],
    queryFn: () => apiFetch<unknown[]>('/notifications?unread_only=true'),
    enabled: Boolean(user),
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
      <p className="mt-1 text-sm capitalize text-slate-600">Role: {user.role.replace('_', ' ')}</p>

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
              to="/interviews"
              className="rounded-lg border border-slate-300 bg-white px-4 py-2 text-sm font-semibold text-slate-700 hover:bg-slate-50"
            >
              Interviews ({myInterviews.data?.length ?? 0})
            </Link>
            <Link
              to="/notifications"
              className="rounded-lg border border-slate-300 bg-white px-4 py-2 text-sm font-semibold text-slate-700 hover:bg-slate-50"
            >
              Notifications ({unreadNotes.data?.length ?? 0} unread)
            </Link>
          </div>
        </>
      )}

      {isCandidate && (
        <>
          <div className="mt-6 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
              <div className="text-xs font-medium text-slate-500">Applications</div>
              <div className="mt-1 text-2xl font-bold text-slate-900">{myApps.data?.length ?? 0}</div>
            </div>
            <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
              <div className="text-xs font-medium text-slate-500">Interviews</div>
              <div className="mt-1 text-2xl font-bold text-slate-900">{myInterviews.data?.length ?? 0}</div>
            </div>
            <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
              <div className="text-xs font-medium text-slate-500">Unread Alerts</div>
              <div className="mt-1 text-2xl font-bold text-slate-900">{unreadNotes.data?.length ?? 0}</div>
            </div>
            <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
              <div className="text-xs font-medium text-slate-500">Profile Complete</div>
              <div className="mt-1 text-2xl font-bold text-slate-900">
                {completion.data ? `${completion.data.completion_percent}%` : '—'}
              </div>
            </div>
          </div>

          {completion.data && completion.data.missing_fields.length > 0 && (
            <div className="mt-4 rounded-xl border border-amber-200 bg-amber-50 p-4 text-sm text-amber-800">
              Complete your profile by adding:{' '}
              <strong>{completion.data.missing_fields.join(', ')}</strong>.
            </div>
          )}

          <div className="mt-6 flex flex-wrap gap-3">
            <Link
              to="/applications"
              className="rounded-lg bg-brand-600 px-4 py-2 text-sm font-semibold text-white hover:bg-brand-700"
            >
              View My Applications
            </Link>
            <Link
              to="/interviews"
              className="rounded-lg border border-slate-300 bg-white px-4 py-2 text-sm font-semibold text-slate-700 hover:bg-slate-50"
            >
              My Interviews
            </Link>
            <Link
              to="/notifications"
              className="rounded-lg border border-slate-300 bg-white px-4 py-2 text-sm font-semibold text-slate-700 hover:bg-slate-50"
            >
              Notifications
            </Link>
            <Link
              to="/jobs"
              className="rounded-lg border border-slate-300 bg-white px-4 py-2 text-sm font-semibold text-slate-700 hover:bg-slate-50"
            >
              Browse Open Roles
            </Link>
          </div>
        </>
      )}
    </section>
  );
}
