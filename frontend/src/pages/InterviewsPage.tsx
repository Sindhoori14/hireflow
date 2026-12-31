import { useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { Calendar, CheckCircle2, ClipboardList, MapPin, Video } from 'lucide-react';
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

interface ScorecardResponse {
  interview_id: string;
  responses: number;
  averages: {
    overall_rating: number;
    technical_score: number;
    communication_score: number;
    problem_solving_score: number;
  } | null;
  feedback: Array<{
    id: string;
    overall_rating: number;
    technical_score: number;
    communication_score: number;
    problem_solving_score: number;
    recommendation: string;
    strengths: string | null;
    concerns: string | null;
  }>;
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
  const isStaff = Boolean(user && user.role !== 'candidate');
  const canManage = Boolean(user && (user.role === 'admin' || user.role === 'recruiter'));

  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [overallRating, setOverallRating] = useState(4);
  const [technicalScore, setTechnicalScore] = useState(4);
  const [communicationScore, setCommunicationScore] = useState(4);
  const [problemSolvingScore, setProblemSolvingScore] = useState(4);
  const [recommendation, setRecommendation] = useState('yes');
  const [strengths, setStrengths] = useState('');
  const [concerns, setConcerns] = useState('');
  const [actionError, setActionError] = useState<string | null>(null);
  const [actionSuccess, setActionSuccess] = useState<string | null>(null);

  const interviewsQuery = useQuery({
    queryKey: ['my-interviews'],
    queryFn: () => apiFetch<InterviewItem[]>('/interviews/mine'),
    enabled: Boolean(user),
  });

  const scorecardQuery = useQuery({
    queryKey: ['interview-scorecard', selectedId],
    queryFn: () => apiFetch<ScorecardResponse>(`/interviews/${selectedId}/scorecard`),
    enabled: Boolean(selectedId && isStaff),
  });

  const cancelMutation = useMutation({
    mutationFn: (id: string) => apiFetch(`/interviews/${id}/cancel`, { method: 'POST' }),
    onSuccess: () => {
      setActionError(null);
      setActionSuccess('Interview cancelled.');
      qc.invalidateQueries({ queryKey: ['my-interviews'] });
    },
    onError: (err: Error) => {
      setActionSuccess(null);
      setActionError(err.message);
    },
  });

  const completeMutation = useMutation({
    mutationFn: (id: string) => apiFetch(`/interviews/${id}/complete`, { method: 'POST' }),
    onSuccess: () => {
      setActionError(null);
      setActionSuccess('Interview marked as completed.');
      qc.invalidateQueries({ queryKey: ['my-interviews'] });
    },
    onError: (err: Error) => {
      setActionSuccess(null);
      setActionError(err.message);
    },
  });

  const feedbackMutation = useMutation({
    mutationFn: (id: string) =>
      apiFetch(`/interviews/${id}/feedback`, {
        method: 'POST',
        body: JSON.stringify({
          overall_rating: overallRating,
          technical_score: technicalScore,
          communication_score: communicationScore,
          problem_solving_score: problemSolvingScore,
          recommendation,
          strengths: strengths.trim() || null,
          concerns: concerns.trim() || null,
        }),
      }),
    onSuccess: (_data, id) => {
      setActionError(null);
      setActionSuccess('Feedback submitted.');
      setStrengths('');
      setConcerns('');
      qc.invalidateQueries({ queryKey: ['interview-scorecard', id] });
    },
    onError: (err: Error) => {
      setActionSuccess(null);
      setActionError(err.message);
    },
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
        View upcoming and past interviews with schedule details, status updates, and evaluations.
      </p>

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
          {interviewsQuery.data.map((iv) => {
            const isOpen = selectedId === iv.id;
            return (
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

                <div className="mt-4 flex flex-wrap gap-2">
                  {isStaff && (
                    <button
                      type="button"
                      onClick={() => setSelectedId(isOpen ? null : iv.id)}
                      className="inline-flex items-center gap-1 rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-50"
                    >
                      <ClipboardList className="h-3.5 w-3.5" aria-hidden="true" />
                      {isOpen ? 'Hide scorecard' : 'Scorecard & feedback'}
                    </button>
                  )}
                  {canManage && iv.status === 'scheduled' && (
                    <>
                      <button
                        type="button"
                        disabled={completeMutation.isPending}
                        onClick={() => completeMutation.mutate(iv.id)}
                        className="inline-flex items-center gap-1 rounded-lg border border-emerald-200 bg-emerald-50 px-3 py-1.5 text-xs font-semibold text-emerald-700 hover:bg-emerald-100 disabled:opacity-60"
                      >
                        <CheckCircle2 className="h-3.5 w-3.5" aria-hidden="true" />
                        Mark complete
                      </button>
                      <button
                        type="button"
                        disabled={cancelMutation.isPending}
                        onClick={() => cancelMutation.mutate(iv.id)}
                        className="rounded-lg border border-red-200 bg-red-50 px-3 py-1.5 text-xs font-semibold text-red-700 hover:bg-red-100 disabled:opacity-60"
                      >
                        Cancel interview
                      </button>
                    </>
                  )}
                </div>

                {isOpen && isStaff && (
                  <div className="mt-4 space-y-4 border-t border-slate-100 pt-4">
                    {scorecardQuery.data && scorecardQuery.data.averages && (
                      <div className="grid gap-2 rounded-lg bg-slate-50 p-3 text-xs sm:grid-cols-4">
                        <div>Overall: <strong>{scorecardQuery.data.averages.overall_rating}/5</strong></div>
                        <div>Technical: <strong>{scorecardQuery.data.averages.technical_score}/5</strong></div>
                        <div>Communication: <strong>{scorecardQuery.data.averages.communication_score}/5</strong></div>
                        <div>Problem Solving: <strong>{scorecardQuery.data.averages.problem_solving_score}/5</strong></div>
                      </div>
                    )}

                    {iv.status !== 'cancelled' && (
                      <form
                        onSubmit={(e) => {
                          e.preventDefault();
                          feedbackMutation.mutate(iv.id);
                        }}
                        className="space-y-3"
                      >
                        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-5">
                          <label className="text-xs font-medium text-slate-700">
                            Overall
                            <input
                              type="number"
                              min={1}
                              max={5}
                              value={overallRating}
                              onChange={(e) => setOverallRating(Number(e.target.value))}
                              className="mt-1 w-full rounded border border-slate-300 px-2 py-1 text-xs"
                            />
                          </label>
                          <label className="text-xs font-medium text-slate-700">
                            Technical
                            <input
                              type="number"
                              min={1}
                              max={5}
                              value={technicalScore}
                              onChange={(e) => setTechnicalScore(Number(e.target.value))}
                              className="mt-1 w-full rounded border border-slate-300 px-2 py-1 text-xs"
                            />
                          </label>
                          <label className="text-xs font-medium text-slate-700">
                            Communication
                            <input
                              type="number"
                              min={1}
                              max={5}
                              value={communicationScore}
                              onChange={(e) => setCommunicationScore(Number(e.target.value))}
                              className="mt-1 w-full rounded border border-slate-300 px-2 py-1 text-xs"
                            />
                          </label>
                          <label className="text-xs font-medium text-slate-700">
                            Problem Solving
                            <input
                              type="number"
                              min={1}
                              max={5}
                              value={problemSolvingScore}
                              onChange={(e) => setProblemSolvingScore(Number(e.target.value))}
                              className="mt-1 w-full rounded border border-slate-300 px-2 py-1 text-xs"
                            />
                          </label>
                          <label className="text-xs font-medium text-slate-700">
                            Recommendation
                            <select
                              value={recommendation}
                              onChange={(e) => setRecommendation(e.target.value)}
                              className="mt-1 w-full rounded border border-slate-300 px-2 py-1 text-xs"
                            >
                              <option value="strong_yes">Strong Yes</option>
                              <option value="yes">Yes</option>
                              <option value="neutral">Neutral</option>
                              <option value="no">No</option>
                              <option value="strong_no">Strong No</option>
                            </select>
                          </label>
                        </div>
                        <div className="grid gap-3 sm:grid-cols-2">
                          <label className="text-xs font-medium text-slate-700">
                            Strengths
                            <input
                              type="text"
                              value={strengths}
                              onChange={(e) => setStrengths(e.target.value)}
                              className="mt-1 w-full rounded border border-slate-300 px-2 py-1 text-xs"
                            />
                          </label>
                          <label className="text-xs font-medium text-slate-700">
                            Concerns
                            <input
                              type="text"
                              value={concerns}
                              onChange={(e) => setConcerns(e.target.value)}
                              className="mt-1 w-full rounded border border-slate-300 px-2 py-1 text-xs"
                            />
                          </label>
                        </div>
                        <button
                          type="submit"
                          disabled={feedbackMutation.isPending}
                          className="rounded-lg bg-brand-600 px-4 py-1.5 text-xs font-semibold text-white hover:bg-brand-700 disabled:opacity-60"
                        >
                          Submit feedback
                        </button>
                      </form>
                    )}
                  </div>
                )}
              </article>
            );
          })}
        </div>
      )}
    </section>
  );
}
