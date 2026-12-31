import { useCallback, useEffect, useState } from 'react';
import { Columns2, FileSearch, Search, SlidersHorizontal, Sparkles } from 'lucide-react';
import { apiFetch } from '../lib/api';

interface JobOption {
  id: string;
  title: string;
  status: string;
}

interface DiscoveredCandidate {
  application_id: string;
  candidate_profile_id: string;
  resume_id: string | null;
  status: string;
  headline: string | null;
  years_experience: number;
  skills: string[];
  education: Array<Record<string, string>>;
  overall_score: number;
  semantic_score: number;
  required_skill_score: number;
  preferred_skill_score: number;
  experience_score: number;
  matched_required_skills: string[];
  matched_preferred_skills: string[];
  missing_required_skills: string[];
  missing_preferred_skills: string[];
  relevant_projects: string[];
  explanation: string;
}

interface DiscoveryResponse {
  job_id: string;
  job_title: string;
  total: number;
  page: number;
  page_size: number;
  items: DiscoveredCandidate[];
  fairness_notice: string;
}

interface ParsedResumeView {
  resume_id: string;
  parse_status: string;
  parse_error?: string | null;
  extracted_skills: string[];
  extracted_education: Array<Record<string, string>>;
  extracted_experience: Array<Record<string, string>>;
  total_years_experience: number;
  confidence_score: number;
  user_corrected: boolean;
}

export function CandidateDiscoveryPage() {
  const [jobs, setJobs] = useState<JobOption[]>([]);
  const [selectedJobId, setSelectedJobId] = useState('');
  const [q, setQ] = useState('');
  const [skill, setSkill] = useState('');
  const [minYears, setMinYears] = useState('0');
  const [sortBy, setSortBy] = useState<'score' | 'experience' | 'required_skills'>('score');
  const [page, setPage] = useState(1);

  const [data, setData] = useState<DiscoveryResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const [selectedIds, setSelectedIds] = useState<string[]>([]);
  const [comparison, setComparison] = useState<DiscoveredCandidate[] | null>(null);
  const [compareLoading, setCompareLoading] = useState(false);

  const [resumeAnalysis, setResumeAnalysis] = useState<ParsedResumeView | null>(null);
  const [resumeError, setResumeError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    apiFetch<JobOption[] | { items: JobOption[] }>('/jobs')
      .then((res) => {
        if (!active) return;
        const list = Array.isArray(res) ? res : res.items || [];
        setJobs(list);
        if (list.length > 0) {
          setSelectedJobId((prev) => prev || list[0].id);
        }
      })
      .catch((err: unknown) => {
        if (active) setError(err instanceof Error ? err.message : 'Unable to load jobs');
      });
    return () => {
      active = false;
    };
  }, []);

  const fetchCandidates = useCallback(async () => {
    if (!selectedJobId) return;
    setLoading(true);
    setError(null);
    try {
      const params = new URLSearchParams({
        sort_by: sortBy,
        page: String(page),
        page_size: '10',
      });
      if (q.trim()) params.set('q', q.trim());
      if (skill.trim()) params.set('skill', skill.trim());
      if (Number(minYears) > 0) params.set('min_years', minYears);
      const res = await apiFetch<DiscoveryResponse>(
        `/jobs/${selectedJobId}/discover-candidates?${params.toString()}`,
      );
      setData(res);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : 'Failed to load candidates');
      setData(null);
    } finally {
      setLoading(false);
    }
  }, [selectedJobId, sortBy, page, q, skill, minYears]);

  useEffect(() => {
    fetchCandidates();
  }, [fetchCandidates]);

  const toggleSelect = (appId: string) => {
    setSelectedIds((prev) => {
      if (prev.includes(appId)) return prev.filter((id) => id !== appId);
      if (prev.length >= 5) return prev;
      return [...prev, appId];
    });
  };

  const handleCompare = async () => {
    if (!selectedJobId || selectedIds.length < 2) return;
    setCompareLoading(true);
    setError(null);
    try {
      const res = await apiFetch<{ candidates: DiscoveredCandidate[] }>(
        `/jobs/${selectedJobId}/compare-candidates`,
        {
          method: 'POST',
          body: JSON.stringify({ application_ids: selectedIds }),
        },
      );
      setComparison(res.candidates);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : 'Failed to compare candidates');
    } finally {
      setCompareLoading(false);
    }
  };

  const handleInspectResume = async (resumeId: string) => {
    setResumeError(null);
    try {
      const res = await apiFetch<ParsedResumeView>(`/resumes/${resumeId}/parsed`);
      setResumeAnalysis(res);
    } catch (err: unknown) {
      setResumeAnalysis(null);
      setResumeError(err instanceof Error ? err.message : 'Unable to load resume analysis');
    }
  };

  const totalPages = data ? Math.max(1, Math.ceil(data.total / data.page_size)) : 1;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="flex items-center gap-2 text-2xl font-bold text-slate-900">
            <Sparkles className="h-6 w-6 text-brand-600" aria-hidden="true" />
            Candidate Discovery
          </h1>
          <p className="mt-1 text-sm text-slate-600">
            Rank, filter, and compare applicants using explainable, bias-aware skill and experience signals.
          </p>
        </div>
        <button
          type="button"
          disabled={selectedIds.length < 2 || compareLoading}
          onClick={handleCompare}
          className="inline-flex items-center gap-2 rounded-lg bg-brand-600 px-4 py-2 text-sm font-semibold text-white hover:bg-brand-700 disabled:cursor-not-allowed disabled:opacity-50"
        >
          <Columns2 className="h-4 w-4" aria-hidden="true" />
          {compareLoading ? 'Comparing...' : `Compare Selected (${selectedIds.length})`}
        </button>
      </div>

      <section
        aria-label="Discovery filters"
        className="grid gap-3 rounded-xl border border-slate-200 bg-white p-4 sm:grid-cols-2 lg:grid-cols-5"
      >
        <label className="block text-xs font-medium text-slate-600">
          Job Opening
          <select
            aria-label="Job Opening"
            value={selectedJobId}
            onChange={(e) => {
              setSelectedJobId(e.target.value);
              setSelectedIds([]);
              setComparison(null);
              setPage(1);
            }}
            className="mt-1 w-full rounded-lg border border-slate-300 px-2.5 py-2 text-sm text-slate-900"
          >
            {jobs.length === 0 && <option value="">No jobs available</option>}
            {jobs.map((job) => (
              <option key={job.id} value={job.id}>
                {job.title}
              </option>
            ))}
          </select>
        </label>

        <label className="block text-xs font-medium text-slate-600">
          Search
          <div className="relative mt-1">
            <Search className="pointer-events-none absolute left-2.5 top-2.5 h-4 w-4 text-slate-400" aria-hidden="true" />
            <input
              type="text"
              value={q}
              onChange={(e) => {
                setQ(e.target.value);
                setPage(1);
              }}
              placeholder="Headline or skill"
              className="w-full rounded-lg border border-slate-300 py-2 pl-8 pr-2.5 text-sm text-slate-900"
            />
          </div>
        </label>

        <label className="block text-xs font-medium text-slate-600">
          Required Skill
          <input
            type="text"
            value={skill}
            onChange={(e) => {
              setSkill(e.target.value);
              setPage(1);
            }}
            placeholder="e.g. python"
            className="mt-1 w-full rounded-lg border border-slate-300 px-2.5 py-2 text-sm text-slate-900"
          />
        </label>

        <label className="block text-xs font-medium text-slate-600">
          Min Years
          <input
            type="number"
            min={0}
            max={60}
            value={minYears}
            onChange={(e) => {
              setMinYears(e.target.value);
              setPage(1);
            }}
            className="mt-1 w-full rounded-lg border border-slate-300 px-2.5 py-2 text-sm text-slate-900"
          />
        </label>

        <label className="block text-xs font-medium text-slate-600">
          <span className="inline-flex items-center gap-1">
            <SlidersHorizontal className="h-3.5 w-3.5" aria-hidden="true" />
            Sort By
          </span>
          <select
            aria-label="Sort By"
            value={sortBy}
            onChange={(e) => {
              setSortBy(e.target.value as 'score' | 'experience' | 'required_skills');
              setPage(1);
            }}
            className="mt-1 w-full rounded-lg border border-slate-300 px-2.5 py-2 text-sm text-slate-900"
          >
            <option value="score">Overall match</option>
            <option value="required_skills">Required skill coverage</option>
            <option value="experience">Years experience</option>
          </select>
        </label>
      </section>

      {error && (
        <div role="alert" className="rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">
          {error}
        </div>
      )}

      {data?.fairness_notice && (
        <p className="rounded-lg border border-brand-100 bg-brand-50 px-4 py-2 text-xs text-brand-800">
          {data.fairness_notice}
        </p>
      )}

      {loading ? (
        <div className="h-40 animate-pulse rounded-xl border border-slate-200 bg-white" role="status">
          <span className="sr-only">Loading candidates...</span>
        </div>
      ) : data && data.items.length === 0 ? (
        <div className="rounded-xl border border-dashed border-slate-300 bg-white p-8 text-center text-sm text-slate-600">
          No matching applicants found for the selected job and filters.
        </div>
      ) : (
        <div className="space-y-4">
          {data?.items.map((item) => {
            const checked = selectedIds.includes(item.application_id);
            return (
              <article
                key={item.application_id}
                className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm"
              >
                <div className="flex flex-wrap items-start justify-between gap-4">
                  <div className="flex items-start gap-3">
                    <input
                      type="checkbox"
                      aria-label={`Select application ${item.application_id} for comparison`}
                      checked={checked}
                      onChange={() => toggleSelect(item.application_id)}
                      className="mt-1 h-4 w-4 rounded border-slate-300 text-brand-600"
                    />
                    <div>
                      <h2 className="font-semibold text-slate-900">
                        {item.headline || `Applicant ${item.application_id.slice(0, 8)}`}
                      </h2>
                      <p className="text-xs text-slate-500">
                        Stage: <span className="font-medium capitalize">{item.status}</span> ·{' '}
                        {item.years_experience} yrs experience
                      </p>
                    </div>
                  </div>
                  <div className="flex items-center gap-3">
                    <span className="rounded-full bg-brand-50 px-3 py-1 text-sm font-semibold text-brand-700">
                      {Math.round(item.overall_score)}% Match
                    </span>
                    {item.resume_id && (
                      <button
                        type="button"
                        onClick={() => handleInspectResume(item.resume_id!)}
                        className="inline-flex items-center gap-1 rounded-lg border border-slate-300 px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50"
                      >
                        <FileSearch className="h-3.5 w-3.5" aria-hidden="true" />
                        Resume analysis
                      </button>
                    )}
                  </div>
                </div>

                <p className="mt-3 text-sm text-slate-700">{item.explanation}</p>

                <div className="mt-4 grid gap-3 text-xs sm:grid-cols-2 lg:grid-cols-4">
                  <div className="rounded-lg bg-slate-50 p-2.5">
                    <span className="text-slate-500">Required Skills</span>
                    <div className="mt-0.5 font-semibold text-slate-900">
                      {Math.round(item.required_skill_score * 100)}%
                    </div>
                  </div>
                  <div className="rounded-lg bg-slate-50 p-2.5">
                    <span className="text-slate-500">Preferred Skills</span>
                    <div className="mt-0.5 font-semibold text-slate-900">
                      {Math.round(item.preferred_skill_score * 100)}%
                    </div>
                  </div>
                  <div className="rounded-lg bg-slate-50 p-2.5">
                    <span className="text-slate-500">Experience Fit</span>
                    <div className="mt-0.5 font-semibold text-slate-900">
                      {Math.round(item.experience_score * 100)}%
                    </div>
                  </div>
                  <div className="rounded-lg bg-slate-50 p-2.5">
                    <span className="text-slate-500">Semantic Fit</span>
                    <div className="mt-0.5 font-semibold text-slate-900">
                      {Math.round(item.semantic_score * 100)}%
                    </div>
                  </div>
                </div>

                <div className="mt-3 flex flex-wrap gap-1.5">
                  {item.matched_required_skills.map((s) => (
                    <span key={`mr-${s}`} className="rounded-full bg-emerald-50 px-2.5 py-0.5 text-xs font-medium text-emerald-700">
                      {s}
                    </span>
                  ))}
                  {item.missing_required_skills.map((s) => (
                    <span key={`xr-${s}`} className="rounded-full bg-amber-50 px-2.5 py-0.5 text-xs font-medium text-amber-800">
                      Missing: {s}
                    </span>
                  ))}
                </div>
              </article>
            );
          })}

          {totalPages > 1 && (
            <div className="flex items-center justify-between pt-2 text-sm text-slate-600">
              <span>
                Page {page} of {totalPages} ({data?.total} total)
              </span>
              <div className="flex gap-2">
                <button
                  type="button"
                  disabled={page <= 1}
                  onClick={() => setPage((p) => Math.max(1, p - 1))}
                  className="rounded-lg border border-slate-300 px-3 py-1 disabled:opacity-40"
                >
                  Previous
                </button>
                <button
                  type="button"
                  disabled={page >= totalPages}
                  onClick={() => setPage((p) => p + 1)}
                  className="rounded-lg border border-slate-300 px-3 py-1 disabled:opacity-40"
                >
                  Next
                </button>
              </div>
            </div>
          )}
        </div>
      )}

      {comparison && (
        <section aria-label="Candidate comparison" className="rounded-xl border border-slate-200 bg-white p-5">
          <div className="flex items-center justify-between">
            <h2 className="text-lg font-semibold text-slate-900">Side-by-Side Comparison</h2>
            <button
              type="button"
              onClick={() => setComparison(null)}
              className="text-xs font-medium text-slate-500 hover:text-slate-800"
            >
              Close
            </button>
          </div>
          <div className="mt-4 overflow-x-auto">
            <table className="w-full min-w-[600px] border-collapse text-left text-sm">
              <thead>
                <tr className="border-b border-slate-200 text-xs uppercase text-slate-500">
                  <th className="py-2 pr-4">Metric</th>
                  {comparison.map((c) => (
                    <th key={c.application_id} className="py-2 pr-4">
                      {c.headline || c.application_id.slice(0, 8)}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                <tr>
                  <td className="py-2 pr-4 font-medium text-slate-700">Overall Match</td>
                  {comparison.map((c) => (
                    <td key={c.application_id} className="py-2 pr-4 font-semibold text-brand-700">
                      {Math.round(c.overall_score)}%
                    </td>
                  ))}
                </tr>
                <tr>
                  <td className="py-2 pr-4 font-medium text-slate-700">Required Coverage</td>
                  {comparison.map((c) => (
                    <td key={c.application_id} className="py-2 pr-4">
                      {Math.round(c.required_skill_score * 100)}%
                    </td>
                  ))}
                </tr>
                <tr>
                  <td className="py-2 pr-4 font-medium text-slate-700">Experience</td>
                  {comparison.map((c) => (
                    <td key={c.application_id} className="py-2 pr-4">
                      {c.years_experience} yrs
                    </td>
                  ))}
                </tr>
                <tr>
                  <td className="py-2 pr-4 font-medium text-slate-700">Missing Required</td>
                  {comparison.map((c) => (
                    <td key={c.application_id} className="py-2 pr-4 text-xs text-amber-800">
                      {c.missing_required_skills.length ? c.missing_required_skills.join(', ') : 'None'}
                    </td>
                  ))}
                </tr>
                <tr>
                  <td className="py-2 pr-4 font-medium text-slate-700">Relevant Projects</td>
                  {comparison.map((c) => (
                    <td key={c.application_id} className="py-2 pr-4 text-xs text-slate-600">
                      {c.relevant_projects.length ? c.relevant_projects.join(', ') : 'None listed'}
                    </td>
                  ))}
                </tr>
              </tbody>
            </table>
          </div>
        </section>
      )}

      {(resumeAnalysis || resumeError) && (
        <section aria-label="Resume analysis" className="rounded-xl border border-slate-200 bg-white p-5">
          <div className="flex items-center justify-between">
            <h2 className="text-lg font-semibold text-slate-900">Resume Extraction Analysis</h2>
            <button
              type="button"
              onClick={() => {
                setResumeAnalysis(null);
                setResumeError(null);
              }}
              className="text-xs font-medium text-slate-500 hover:text-slate-800"
            >
              Close
            </button>
          </div>
          {resumeError ? (
            <p className="mt-2 text-sm text-red-700">{resumeError}</p>
          ) : (
            resumeAnalysis && (
              <div className="mt-3 space-y-2 text-sm text-slate-700">
                <p>
                  Status: <span className="font-semibold capitalize">{resumeAnalysis.parse_status}</span> ·
                  Confidence: <span className="font-semibold">{Math.round(resumeAnalysis.confidence_score * 100)}%</span> ·
                  Experience: <span className="font-semibold">{resumeAnalysis.total_years_experience} yrs</span>
                </p>
                {resumeAnalysis.parse_error && (
                  <p className="rounded bg-amber-50 px-3 py-2 text-xs text-amber-800">{resumeAnalysis.parse_error}</p>
                )}
                <div className="flex flex-wrap gap-1.5 pt-1">
                  {resumeAnalysis.extracted_skills.map((s) => (
                    <span key={s} className="rounded-full bg-slate-100 px-2.5 py-0.5 text-xs font-medium text-slate-700">
                      {s}
                    </span>
                  ))}
                </div>
              </div>
            )
          )}
        </section>
      )}
    </div>
  );
}
