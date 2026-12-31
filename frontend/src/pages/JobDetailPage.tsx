import { useState } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import { useMutation, useQuery } from '@tanstack/react-query';
import { ArrowLeft, MapPin } from 'lucide-react';
import { apiFetch, getToken, type JobItem } from '../lib/api';

export function JobDetailPage() {
  const { jobId } = useParams<{ jobId: string }>();
  const navigate = useNavigate();
  const [coverLetter, setCoverLetter] = useState('');
  const [feedback, setFeedback] = useState<{ kind: 'ok' | 'error'; text: string } | null>(null);

  const jobQuery = useQuery({
    queryKey: ['public-job', jobId],
    queryFn: () => apiFetch<JobItem>(`/public/jobs/${jobId}`),
    enabled: Boolean(jobId),
  });

  const applyMutation = useMutation({
    mutationFn: () =>
      apiFetch('/applications', {
        method: 'POST',
        body: JSON.stringify({
          job_id: jobId,
          cover_letter: coverLetter.trim() || null,
        }),
      }),
    onSuccess: () => {
      setFeedback({ kind: 'ok', text: 'Application submitted successfully.' });
      setCoverLetter('');
    },
    onError: (err: Error) => {
      setFeedback({ kind: 'error', text: err.message });
    },
  });

  const handleApply = (e: React.FormEvent) => {
    e.preventDefault();
    setFeedback(null);
    if (!getToken()) {
      navigate('/login');
      return;
    }
    applyMutation.mutate();
  };

  if (jobQuery.isLoading) {
    return (
      <div className="h-48 animate-pulse rounded-xl border border-slate-200 bg-white" role="status">
        <span className="sr-only">Loading job details...</span>
      </div>
    );
  }

  if (jobQuery.isError || !jobQuery.data) {
    return (
      <div className="rounded-xl border border-red-200 bg-red-50 p-6 text-sm text-red-700" role="alert">
        Job posting not found or unavailable.{' '}
        <Link to="/jobs" className="font-semibold underline">
          Back to open positions
        </Link>
      </div>
    );
  }

  const job = jobQuery.data;

  return (
    <section aria-labelledby="job-detail-heading" className="max-w-3xl">
      <Link to="/jobs" className="inline-flex items-center gap-1.5 text-sm font-medium text-brand-700 hover:underline">
        <ArrowLeft className="h-4 w-4" aria-hidden="true" />
        Back to open positions
      </Link>

      <div className="mt-4 rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
        <div className="flex flex-wrap items-start justify-between gap-2">
          <h1 id="job-detail-heading" className="text-2xl font-bold text-slate-900">
            {job.title}
          </h1>
          <span className="rounded-full bg-brand-50 px-3 py-1 text-xs font-semibold text-brand-700">
            {job.category}
          </span>
        </div>

        <div className="mt-3 flex flex-wrap gap-4 text-xs text-slate-600">
          <span className="inline-flex items-center gap-1">
            <MapPin className="h-3.5 w-3.5" aria-hidden="true" />
            {job.is_remote ? 'Remote' : job.location}
          </span>
          <span>{job.employment_type.replace('_', ' ')}</span>
          <span>{job.experience_level}</span>
          {job.salary_min && job.salary_max && (
            <span>
              {job.currency} {job.salary_min.toLocaleString()}–{job.salary_max.toLocaleString()}
            </span>
          )}
        </div>

        <div className="mt-6 space-y-4 text-sm text-slate-700">
          <div>
            <h2 className="font-semibold text-slate-900">About the Role</h2>
            <p className="mt-1 whitespace-pre-line">{job.description}</p>
          </div>
          {job.requirements && (
            <div>
              <h2 className="font-semibold text-slate-900">Requirements</h2>
              <p className="mt-1 whitespace-pre-line">{job.requirements}</p>
            </div>
          )}
        </div>

        <form onSubmit={handleApply} className="mt-8 border-t border-slate-200 pt-6">
          <h2 className="text-base font-semibold text-slate-900">Apply for this role</h2>
          <label htmlFor="cover-letter" className="mt-3 block text-sm font-medium text-slate-700">
            Cover letter (optional)
          </label>
          <textarea
            id="cover-letter"
            rows={4}
            maxLength={4000}
            value={coverLetter}
            onChange={(e) => setCoverLetter(e.target.value)}
            placeholder="Share why you are a great fit for this position..."
            className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-brand-500 focus:outline-none focus:ring-2 focus:ring-brand-100"
          />

          {feedback && (
            <div
              role={feedback.kind === 'error' ? 'alert' : 'status'}
              className={`mt-3 rounded-lg border p-3 text-sm ${
                feedback.kind === 'error'
                  ? 'border-red-200 bg-red-50 text-red-700'
                  : 'border-emerald-200 bg-emerald-50 text-emerald-800'
              }`}
            >
              {feedback.text}
            </div>
          )}

          <div className="mt-4 flex flex-wrap gap-3">
            <button
              type="submit"
              disabled={applyMutation.isPending}
              className="rounded-lg bg-brand-600 px-5 py-2.5 text-sm font-semibold text-white hover:bg-brand-700 disabled:opacity-60"
            >
              {applyMutation.isPending ? 'Submitting...' : 'Submit application'}
            </button>
            <Link
              to="/applications"
              className="rounded-lg border border-slate-300 bg-white px-5 py-2.5 text-sm font-semibold text-slate-700 hover:bg-slate-50"
            >
              View my applications
            </Link>
          </div>
        </form>
      </div>
    </section>
  );
}
