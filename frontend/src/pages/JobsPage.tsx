import { useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { Link } from 'react-router-dom';
import { MapPin, Search } from 'lucide-react';
import { apiFetch, type JobItem } from '../lib/api';

interface JobListResp {
  items: JobItem[];
  total: number;
}

export function JobsPage() {
  const [search, setSearch] = useState('');
  const query = useQuery({
    queryKey: ['public-jobs', search],
    queryFn: () => apiFetch<JobListResp>(`/public/jobs${search ? `?q=${encodeURIComponent(search)}` : ''}`),
  });

  return (
    <section aria-labelledby="jobs-heading">
      <div className="flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <h1 id="jobs-heading" className="text-2xl font-bold text-slate-900">Open Positions</h1>
          <p className="mt-1 text-sm text-slate-600">Explore verified opportunities published by hiring teams.</p>
        </div>
        <div className="relative w-full sm:w-72">
          <Search className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-slate-400" aria-hidden="true" />
          <label htmlFor="job-search" className="sr-only">Search jobs</label>
          <input
            id="job-search"
            type="search"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search roles or skills..."
            className="w-full rounded-lg border border-slate-300 bg-white py-2 pl-9 pr-3 text-sm focus:border-brand-500 focus:outline-none focus:ring-2 focus:ring-brand-100"
          />
        </div>
      </div>

      {query.isLoading && (
        <div className="mt-6 grid gap-4 sm:grid-cols-2" role="status" aria-live="polite">
          {[1, 2].map((i) => (
            <div key={i} className="h-32 animate-pulse rounded-xl border border-slate-200 bg-white" />
          ))}
        </div>
      )}

      {query.isError && (
        <div className="mt-6 rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-700" role="alert">
          Unable to load jobs right now. Please confirm the backend API is running.
        </div>
      )}

      {query.data && query.data.items.length === 0 && (
        <div className="mt-6 rounded-xl border border-dashed border-slate-300 bg-white p-8 text-center text-sm text-slate-600">
          No published roles match your search yet.
        </div>
      )}

      {query.data && query.data.items.length > 0 && (
        <div className="mt-6 grid gap-4 sm:grid-cols-2">
          {query.data.items.map((job) => (
            <article key={job.id} className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
              <div className="flex items-start justify-between gap-2">
                <h2 className="text-base font-semibold text-slate-900">
                  <Link to={`/jobs/${job.id}`} className="hover:text-brand-700 hover:underline">
                    {job.title}
                  </Link>
                </h2>
                <span className="rounded-full bg-brand-50 px-2.5 py-0.5 text-xs font-medium text-brand-700">
                  {job.category}
                </span>
              </div>
              <p className="mt-2 line-clamp-2 text-sm text-slate-600">{job.description}</p>
              <div className="mt-4 flex flex-wrap items-center gap-3 text-xs text-slate-500">
                <span className="inline-flex items-center gap-1">
                  <MapPin className="h-3.5 w-3.5" aria-hidden="true" />
                  {job.is_remote ? 'Remote' : job.location}
                </span>
                <span>{job.employment_type.replace('_', ' ')}</span>
                {job.salary_min && job.salary_max && (
                  <span>{job.currency} {job.salary_min.toLocaleString()}–{job.salary_max.toLocaleString()}</span>
                )}
              </div>
            </article>
          ))}
        </div>
      )}
    </section>
  );
}
