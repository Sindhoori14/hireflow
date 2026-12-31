import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { RecommendationsPage } from './RecommendationsPage';

afterEach(() => {
  vi.restoreAllMocks();
});

describe('RecommendationsPage', () => {
  it('renders ranked job recommendations and opens skill-gap analysis', async () => {
    vi.spyOn(globalThis, 'fetch').mockImplementation(async (input) => {
      const url = String(input);
      if (url.endsWith('/candidates/me/recommendations')) {
        return new Response(
          JSON.stringify([
            {
              job_id: 'job-42',
              title: 'Python API Engineer',
              category: 'Engineering',
              location: 'Remote',
              is_remote: true,
              overall_score: 86.4,
              skill_match_percent: 100.0,
              experience_score: 90.0,
              matched_required_skills: ['python', 'fastapi'],
              matched_preferred_skills: [],
              missing_required_skills: ['docker'],
              explanation: 'Strong alignment on Python and FastAPI.',
              limitations: [],
            },
          ]),
          { status: 200, headers: { 'Content-Type': 'application/json' } },
        );
      }
      if (url.endsWith('/jobs/job-42/skill-gap')) {
        return new Response(
          JSON.stringify({
            job_id: 'job-42',
            job_title: 'Python API Engineer',
            skill_coverage_percent: 66.7,
            matched_required_skills: ['python', 'fastapi'],
            missing_required_skills: ['docker'],
            matched_preferred_skills: [],
            missing_preferred_skills: [],
            suggested_learning_areas: ['docker'],
          }),
          { status: 200, headers: { 'Content-Type': 'application/json' } },
        );
      }
      return new Response('[]', { status: 200 });
    });

    const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
    render(
      <QueryClientProvider client={qc}>
        <MemoryRouter>
          <RecommendationsPage />
        </MemoryRouter>
      </QueryClientProvider>,
    );

    await waitFor(() => {
      expect(screen.getByText('Python API Engineer')).toBeInTheDocument();
    });
    expect(screen.getByText(/86% match/i)).toBeInTheDocument();
    expect(screen.getByText(/missing: docker/i)).toBeInTheDocument();

    await userEvent.click(screen.getByRole('button', { name: /skill gap analysis/i }));
    await waitFor(() => {
      expect(screen.getByText(/skill coverage: 66.7%/i)).toBeInTheDocument();
    });
  });
});
