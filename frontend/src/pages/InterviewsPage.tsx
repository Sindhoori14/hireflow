import { useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { Calendar, MapPin, Video } from 'lucide-react';
import { apiFetch, type AuthUser } from '../lib/api';

interface InterviewItem {
  id: string;
  application_id: string;
  title: string;
  interview_type: string;
  scheduled_at: string;
  duration_minutes: number;
  meeting_link: string | null;
  location: string | null;
  status: string;
}

function getCurrentUser(): AuthUser | null {
  try {
    const raw = localStorage.getItem('hireflow_user');
    return raw ? (JSON.parse(raw) as AuthUser) : null;
  } catch {
    return null;
  }
}

export function InterviewsPage() {
  const qc = useQueryClient();
  const user = getCurrentUser();
  const canManage = Boolean(user && (user.role === 'admin' || user.role === 'recruiter'));
  const [actionError, setActionError] = useState<string | null>(null);

  const interviewsQuery = useQuery({
    queryKey: ['my-interviews'],
    queryFn: () => apiFetch<InterviewItem[]>('/interviews/mine'),
    enabled: Boolean(user),
  });

  const cancelMutation = useMutation({
    mutationFn: (id: string) => apiFetch(`/interviews/${id}/cancel`, { method: 'POST' }),
    onSuccess: () => {
      setActionError(null);
      qc.invalidateQueries({ queryKey: ['my-interviews'] });
    },
    onError: (err: Error) => setActionError(err.message),
  });

  if (!user) {
    return (
      <div className="rounded-xl border border-slate-200 bg-white p-6 text-sm text-slate-600" role="alert">
        Please sign in to view your interview schedule.
      </div>
    );
  }

  return (
    <section aria-labelledby="interviews-heading" className="max-w-4xl">
      <h1 id="interviews-heading" className="flex items-center gap-2 text-2xl font-bold text-slate-900">
        <Calendar className="h-6 w-6 text-brand-600" aria-hidden="true" />
        Interviews
      </h1>
      <p className="mt-1 text-sm text-slate-600">
        View upcoming and past interviews with schedule details and status.
      </p>

      {actionError && (
        <div className="mt-4 rounded-lg border border-red-200 bg-red-50 p-3 text-sm text-red-700" role="alert">
          {actionError}
        </div>
      )}

      {interviewsQuery.isLoading && (
        <div className="mt-6 space-y-3" role="status">
          {[1, 2].map((i) => (
            <div key={i} className="h-24 animate-pulse rounded-xl border border-slate-200 bg-white" />
          ))}
        </div>
      )}

      {interviewsQuery.isError && (
        <div className="mt-6 rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-700" role="alert">
          Unable to load interviews right now.
        </div>
      )}

      {interviewsQuery.data && interviewsQuery.data.length === 0 && (
        <div className="mt-6 rounded-xl border border-dashed border-slate-300 bg-white p-8 text-center text-sm text-slate-600">
          No interviews scheduled yet.
        </div>
      )}

      {interviewsQuery.data && interviewsQuery.data.length > 0 && (
        <div className="mt-6 space-y-4">
          {interviewsQuery.data.map((iv) => (
            <article key={iv.id} className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
              <div className="flex flex-wrap items-start justify-between gap-2">
                <div>
                  <h2 className="text-base font-semibold text-slate-900">{iv.title}</h2>
                  <p className="mt-0.5 text-xs text-slate-500">
                    {new Date(iv.scheduled_at).toLocaleString()} · {iv.duration_minutes} mins ·{' '}
                    <span className="capitalize">{iv.interview_type.replace('_', ' ')}</span>
                  </p>
                </div>
                <span className="rounded-full bg-slate-100 px-3 py-1 text-xs font-semibold capitalize text-slate-700">
                  {iv.status.replace('_', ' ')}
                </span>
              </div>

              <div className="mt-3 flex flex-wrap gap-4 text-xs text-slate-600">
                {iv.meeting_link && (
                  <a
                    href={iv.meeting_link}
                    target="_blank"
                    rel="noreferrer"
                    className="inline-flex items-center gap-1 font-medium text-brand-700 hover:underline"
                  >
                    <Video className="h-3.5 w-3.5" aria-hidden="true" />
                    Join meeting
                  </a>
                )}
                {iv.location && (
                  <span className="inline-flex items-center gap-1">
                    <MapPin className="h-3.5 w-3.5" aria-hidden="true" />
                    {iv.location}
                  </span>
                )}
              </div>

              {canManage && iv.status === 'scheduled' && (
                <div className="mt-4">
                  <button
                    type="button"
                    disabled={cancelMutation.isPending}
                    onClick={() => cancelMutation.mutate(iv.id)}
                    className="rounded-lg border border-red-200 bg-red-50 px-3 py-1.5 text-xs font-semibold text-red-700 hover:bg-red-100 disabled:opacity-60"
                  >
                    Cancel interview
                  </button>
                </div>
              )}
            </article>
          ))}
        </div>
      )}
    </section>
  );
}
