import { useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { ArrowLeft, Clock, MoveRight } from 'lucide-react';
import { apiFetch, type AuthUser } from '../lib/api';

const PIPELINE_STAGES = [
  'applied',
  'screening',
  'shortlisted',
  'interview',
  'offer',
  'hired',
  'rejected',
] as const;

type Stage = (typeof PIPELINE_STAGES)[number];

// Mirrors backend ALLOWED_TRANSITIONS in app/services/application_lifecycle.py
const ALLOWED_NEXT_STAGES: Record<string, Stage[]> = {
  applied: ['screening', 'shortlisted', 'interview', 'offer', 'hired', 'rejected'],
  screening: ['shortlisted', 'interview', 'offer', 'hired', 'rejected'],
  shortlisted: ['interview', 'offer', 'hired', 'rejected'],
  interview: ['shortlisted', 'offer', 'hired', 'rejected'],
  offer: ['hired', 'rejected'],
  hired: [],
  rejected: [],
  withdrawn: [],
};

interface PipelineCard {
  application_id: string;
  candidate_profile_id: string;
  status: string;
  created_at: string;
}

interface PipelineBoardResponse {
  job_id: string;
  job_title: string;
  stages: Record<string, PipelineCard[]>;
  total: number;
}

interface TimelineEvent {
  type: string;
  timestamp: string;
  summary: string;
  details: string | null;
}

interface TimelineResponse {
  application_id: string;
  events: TimelineEvent[];
}

function getCurrentUser(): AuthUser | null {
  try {
    const raw = localStorage.getItem('hireflow_user');
    return raw ? (JSON.parse(raw) as AuthUser) : null;
  } catch {
    return null;
  }
}

export function PipelineBoardPage() {
  const { jobId } = useParams<{ jobId: string }>();
  const qc = useQueryClient();
  const user = getCurrentUser();
  const isStaff = Boolean(user && user.role !== 'candidate');
  const canMove = Boolean(user && (user.role === 'admin' || user.role === 'recruiter'));

  const [selectedAppId, setSelectedAppId] = useState<string | null>(null);
  const [targetByApp, setTargetByApp] = useState<Record<string, string>>({});
  const [reasonByApp, setReasonByApp] = useState<Record<string, string>>({});
  const [actionError, setActionError] = useState<string | null>(null);
  const [actionSuccess, setActionSuccess] = useState<string | null>(null);

  const boardQuery = useQuery({
    queryKey: ['job-pipeline', jobId],
    queryFn: () => apiFetch<PipelineBoardResponse>(`/jobs/${jobId}/pipeline`),
    enabled: Boolean(jobId && isStaff),
  });

  const timelineQuery = useQuery({
    queryKey: ['application-timeline', selectedAppId],
    queryFn: () => apiFetch<TimelineResponse>(`/applications/${selectedAppId}/timeline`),
    enabled: Boolean(selectedAppId && isStaff),
  });

  const moveMutation = useMutation({
    mutationFn: ({ applicationId, status, reason }: { applicationId: string; status: string; reason?: string }) =>
      apiFetch(`/applications/${applicationId}/status`, {
        method: 'PATCH',
        body: JSON.stringify({ status, reason: reason || null }),
      }),
    onSuccess: (_data, vars) => {
      setActionError(null);
      setActionSuccess(`Moved application ${vars.applicationId.slice(0, 8)} to ${vars.status}.`);
      setTargetByApp((prev) => ({ ...prev, [vars.applicationId]: '' }));
      setReasonByApp((prev) => ({ ...prev, [vars.applicationId]: '' }));
      qc.invalidateQueries({ queryKey: ['job-pipeline', jobId] });
      if (selectedAppId === vars.applicationId) {
        qc.invalidateQueries({ queryKey: ['application-timeline', selectedAppId] });
      }
    },
    onError: (err: Error) => {
      setActionSuccess(null);
      setActionError(err.message);
    },
  });

  const handleMove = (card: PipelineCard) => {
    setActionError(null);
    setActionSuccess(null);
    const nextStage = targetByApp[card.application_id];
    const allowed = ALLOWED_NEXT_STAGES[card.status] ?? [];
    if (!nextStage || !allowed.includes(nextStage as Stage)) {
      setActionError(`Select a valid next stage for status '${card.status}'.`);
      return;
    }
    const reason = (reasonByApp[card.application_id] ?? '').trim();
    if (nextStage === 'rejected' && reason.length < 3) {
      setActionError('Rejection reason must be at least 3 characters.');
      return;
    }
    moveMutation.mutate({
      applicationId: card.application_id,
      status: nextStage,
      reason: reason || `Moved from ${card.status} to ${nextStage}`,
    });
  };

  if (!user || !isStaff) {
    return (
      <div className="rounded-xl border border-amber-200 bg-amber-50 p-6 text-sm text-amber-800" role="alert">
        Recruiter, hiring manager, or admin access is required to view the pipeline board.
      </div>
    );
  }

  return (
    <section aria-labelledby="pipeline-heading">
      <Link to="/dashboard" className="inline-flex items-center gap-1.5 text-sm font-medium text-brand-700 hover:underline">
        <ArrowLeft className="h-4 w-4" aria-hidden="true" />
        Back to dashboard
      </Link>

      <div className="mt-3 flex flex-wrap items-end justify-between gap-2">
        <div>
          <h1 id="pipeline-heading" className="text-2xl font-bold text-slate-900">
            {boardQuery.data ? `${boardQuery.data.job_title} — Pipeline` : 'Pipeline Board'}
          </h1>
          <p className="mt-1 text-sm text-slate-600">
            Move candidates through valid recruitment stages. Terminal states cannot be reopened.
          </p>
        </div>
        {boardQuery.data && (
          <span className="rounded-full bg-slate-100 px-3 py-1 text-xs font-semibold text-slate-700">
            {boardQuery.data.total} total application{boardQuery.data.total === 1 ? '' : 's'}
          </span>
        )}
      </div>

      {actionError && (
        <div className="mt-4 rounded-lg border border-red-200 bg-red-50 p-3 text-sm text-red-700" role="alert">
          {actionError}
        </div>
      )}
      {actionSuccess && (
        <div className="mt-4 rounded-lg border border-emerald-200 bg-emerald-50 p-3 text-sm text-emerald-800" role="status">
          {actionSuccess}
        </div>
      )}

      {boardQuery.isLoading && (
        <div className="mt-6 grid gap-4 sm:grid-cols-2 lg:grid-cols-4" role="status">
          {[1, 2, 3, 4].map((i) => (
            <div key={i} className="h-40 animate-pulse rounded-xl border border-slate-200 bg-white" />
          ))}
        </div>
      )}

      {boardQuery.isError && (
        <div className="mt-6 rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-700" role="alert">
          Unable to load pipeline board for this job.
        </div>
      )}

      {boardQuery.data && boardQuery.data.total === 0 && (
        <div className="mt-6 rounded-xl border border-dashed border-slate-300 bg-white p-8 text-center text-sm text-slate-600">
          No applications have been submitted for this job yet.
        </div>
      )}

      {boardQuery.data && boardQuery.data.total > 0 && (
        <div className="mt-6 flex gap-4 overflow-x-auto pb-4">
          {PIPELINE_STAGES.map((stage) => {
            const cards = boardQuery.data.stages[stage] ?? [];
            return (
              <div
                key={stage}
                data-testid={`stage-column-${stage}`}
                className="min-w-[260px] flex-1 rounded-xl border border-slate-200 bg-slate-100/70 p-3"
              >
                <div className="mb-3 flex items-center justify-between">
                  <h2 className="text-xs font-bold uppercase tracking-wide text-slate-700">
                    {stage}
                  </h2>
                  <span className="rounded-full bg-white px-2 py-0.5 text-xs font-semibold text-slate-600">
                    {cards.length}
                  </span>
                </div>

                {cards.length === 0 ? (
                  <p className="rounded-lg border border-dashed border-slate-300 bg-white/60 p-3 text-center text-xs text-slate-400">
                    No candidates
                  </p>
                ) : (
                  <div className="space-y-3">
                    {cards.map((card) => {
                      const nextOptions = ALLOWED_NEXT_STAGES[card.status] ?? [];
                      const chosen = targetByApp[card.application_id] ?? '';
                      return (
                        <article key={card.application_id} className="rounded-lg border border-slate-200 bg-white p-3 shadow-sm">
                          <p className="text-xs font-semibold text-slate-900">
                            Candidate: {card.candidate_profile_id}
                          </p>
                          <p className="mt-0.5 text-[11px] text-slate-500">
                            App ID: {card.application_id.slice(0, 8)} ·{' '}
                            {new Date(card.created_at).toLocaleDateString()}
                          </p>

                          <button
                            type="button"
                            onClick={() =>
                              setSelectedAppId(
                                selectedAppId === card.application_id ? null : card.application_id,
                              )
                            }
                            className="mt-2 inline-flex items-center gap-1 text-[11px] font-medium text-brand-700 hover:underline"
                          >
                            <Clock className="h-3 w-3" aria-hidden="true" />
                            {selectedAppId === card.application_id ? 'Hide timeline' : 'View timeline'}
                          </button>

                          {canMove && nextOptions.length > 0 && (
                            <div className="mt-2 space-y-2 border-t border-slate-100 pt-2">
                              <label htmlFor={`move-${card.application_id}`} className="sr-only">
                                Move application {card.application_id} to stage
                              </label>
                              <select
                                id={`move-${card.application_id}`}
                                value={chosen}
                                onChange={(e) =>
                                  setTargetByApp((prev) => ({
                                    ...prev,
                                    [card.application_id]: e.target.value,
                                  }))
                                }
                                className="w-full rounded border border-slate-300 px-2 py-1 text-xs focus:border-brand-500 focus:outline-none"
                              >
                                <option value="">Move to...</option>
                                {nextOptions.map((opt) => (
                                  <option key={opt} value={opt}>
                                    {opt}
                                  </option>
                                ))}
                              </select>
                              {chosen === 'rejected' && (
                                <input
                                  type="text"
                                  aria-label={`Rejection reason for ${card.application_id}`}
                                  placeholder="Rejection reason (min 3 chars)"
                                  value={reasonByApp[card.application_id] ?? ''}
                                  onChange={(e) =>
                                    setReasonByApp((prev) => ({
                                      ...prev,
                                      [card.application_id]: e.target.value,
                                    }))
                                  }
                                  className="w-full rounded border border-slate-300 px-2 py-1 text-xs focus:border-brand-500 focus:outline-none"
                                />
                              )}
                              <button
                                type="button"
                                disabled={moveMutation.isPending}
                                onClick={() => handleMove(card)}
                                className="inline-flex w-full items-center justify-center gap-1 rounded bg-brand-600 px-2 py-1 text-xs font-semibold text-white hover:bg-brand-700 disabled:opacity-60"
                              >
                                <MoveRight className="h-3.5 w-3.5" aria-hidden="true" />
                                Move candidate
                              </button>
                            </div>
                          )}

                          {nextOptions.length === 0 && (
                            <p className="mt-2 border-t border-slate-100 pt-2 text-[11px] italic text-slate-400">
                              Terminal stage
                            </p>
                          )}
                        </article>
                      );
                    })}
                  </div>
                )}
              </div>
            );
          })}
        </div>
      )}

      {selectedAppId && (
        <aside className="mt-4 rounded-xl border border-slate-200 bg-white p-5 shadow-sm" aria-label="Application timeline">
          <h2 className="text-sm font-semibold text-slate-900">
            Timeline for Application {selectedAppId.slice(0, 8)}
          </h2>
          {timelineQuery.isLoading && <p className="mt-2 text-xs text-slate-500">Loading timeline...</p>}
          {timelineQuery.isError && <p className="mt-2 text-xs text-red-600">Unable to load timeline.</p>}
          {timelineQuery.data && timelineQuery.data.events.length === 0 && (
            <p className="mt-2 text-xs text-slate-500">No events recorded yet.</p>
          )}
          {timelineQuery.data && timelineQuery.data.events.length > 0 && (
            <ol className="mt-3 space-y-2 text-xs text-slate-700">
              {timelineQuery.data.events.map((ev, idx) => (
                <li key={`${ev.timestamp}-${idx}`} className="flex flex-wrap justify-between gap-2 border-b border-slate-100 pb-2">
                  <span>
                    <strong className="uppercase text-slate-500">{ev.type.replace('_', ' ')}:</strong>{' '}
                    {ev.summary}
                    {ev.details ? ` — ${ev.details}` : ''}
                  </span>
                  <span className="text-slate-400">{new Date(ev.timestamp).toLocaleString()}</span>
                </li>
              ))}
            </ol>
          )}
        </aside>
      )}
    </section>
  );
}
