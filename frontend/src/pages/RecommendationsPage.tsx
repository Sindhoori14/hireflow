import { useState } from 'react';
import { Link } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import { MapPin, Sparkles, Target } from 'lucide-react';
import { apiFetch } from '../lib/api';

interface RecommendationItem {
  job_id: string;
  title: string;
  category: string;
  location: string;
  is_remote: boolean;
  overall_score: number;
  skill_match_percent: number;
  experience_score: number;
  matched_required_skills: string[];
  matched_preferred_skills: string[];
  missing_required_skills: string[];
  explanation: string;
  limitations: string[];
}

interface SkillGapResponse {
  job_id: string;
  job_title: string;
  skill_coverage_percent: number;
  matched_required_skills: string[];
  missing_required_skills: string[];
  matched_preferred_skills: string[];
  missing_preferred_skills: string[];
  suggested_learning_areas: string[];
}

export function RecommendationsPage() {
  const [gapJobId, setGapJobId] = useState<string | null>(null);

  const recsQuery = useQuery({
    queryKey: ['job-recommendations'],
    queryFn: () => apiFetch<RecommendationItem[]>('/candidates/me/recommendations'),
  });

  const gapQuery = useQuery({
    queryKey: ['skill-gap', gapJobId],
    queryFn: () => apiFetch<SkillGapResponse>(`/jobs/${gapJobId}/skill-gap`),
    enabled: Boolean(gapJobId),
  });

  return (
    <section aria-labelledby="recs-heading" className="max-w-4xl">
      <h1 id="recs-heading" className="flex items-center gap-2 text-2xl font-bold text-slate-900">
        <Sparkles className="h-6 w-6 text-brand-600" aria-hidden="true" />
        Recommended Jobs
      </h1>
      <p className="mt-1 text-sm text-slate-600">
        Explainable, bias-aware recommendations based strictly on your skills and experience.
        Already-applied positions are excluded.
      </p>

      {recsQuery.isLoading && (
        <div className="mt-6 space-y-3" role="status">
          {[1, 2].map((i) => (
            <div key={i} className="h-28 animate-pulse rounded-xl border border-slate-200 bg-white" />
          ))}
        </div>
      )}

      {recsQuery.isError && (
        <div className="mt-6 rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-700" role="alert">
          Unable to load job recommendations. Please sign in and try again.
        </div>
      )}

      {recsQuery.data && recsQuery.data.length === 0 && (
        <div className="mt-6 rounded-xl border border-dashed border-slate-300 bg-white p-8 text-center text-sm text-slate-600">
          No new open jobs match right now. Check back after new positions are published.
        </div>
      )}

      {recsQuery.data && recsQuery.data.length > 0 && (
        <div className="mt-6 space-y-4">
          {recsQuery.data.map((rec) => {
            const showGap = gapJobId === rec.job_id;
            return (
              <article key={rec.job_id} className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
                <div className="flex flex-wrap items-start justify-between gap-2">
                  <div>
                    <Link
                      to={`/jobs/${rec.job_id}`}
                      className="text-base font-semibold text-slate-900 hover:text-brand-700 hover:underline"
                    >
                      {rec.title}
                    </Link>
                    <div className="mt-1 flex flex-wrap gap-3 text-xs text-slate-500">
                      <span>{rec.category}</span>
                      <span className="inline-flex items-center gap-1">
                        <MapPin className="h-3.5 w-3.5" aria-hidden="true" />
                        {rec.is_remote ? 'Remote' : rec.location}
                      </span>
                    </div>
                  </div>
                  <span className="rounded-full bg-brand-50 px-3 py-1 text-xs font-bold text-brand-700">
                    {Math.round(rec.overall_score)}% Match
                  </span>
                </div>

                <p className="mt-3 text-sm text-slate-600">{rec.explanation}</p>

                <div className="mt-3 flex flex-wrap gap-2 text-xs">
                  {rec.matched_required_skills.map((s) => (
                    <span key={`m-${s}`} className="rounded-full bg-emerald-50 px-2.5 py-0.5 font-medium text-emerald-700">
                      {s}
                    </span>
                  ))}
                  {rec.missing_required_skills.map((s) => (
                    <span key={`x-${s}`} className="rounded-full bg-amber-50 px-2.5 py-0.5 font-medium text-amber-700">
                      Missing: {s}
                    </span>
                  ))}
                </div>

                <div className="mt-4 flex flex-wrap gap-2">
                  <Link
                    to={`/jobs/${rec.job_id}`}
                    className="rounded-lg bg-brand-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-brand-700"
                  >
                    View &amp; apply
                  </Link>
                  <button
                    type="button"
                    onClick={() => setGapJobId(showGap ? null : rec.job_id)}
                    className="inline-flex items-center gap-1 rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-50"
                  >
                    <Target className="h-3.5 w-3.5" aria-hidden="true" />
                    {showGap ? 'Hide skill gap' : 'Skill gap analysis'}
                  </button>
                </div>

                {showGap && (
                  <div className="mt-4 rounded-lg border border-slate-200 bg-slate-50 p-4 text-xs text-slate-700">
                    {gapQuery.isLoading && <p>Calculating skill gap...</p>}
                    {gapQuery.data && (
                      <div className="space-y-2">
                        <p className="font-semibold text-slate-900">
                          Skill Coverage: {gapQuery.data.skill_coverage_percent}%
                        </p>
                        {gapQuery.data.suggested_learning_areas.length > 0 ? (
                          <p>
                            Suggested learning areas:{' '}
                            <strong>{gapQuery.data.suggested_learning_areas.join(', ')}</strong>
                          </p>
                        ) : (
                          <p className="text-emerald-700">Your profile covers all listed skills for this role.</p>
                        )}
                      </div>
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
