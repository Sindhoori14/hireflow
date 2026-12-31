import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { CandidateDiscoveryPage } from './CandidateDiscoveryPage';

describe('CandidateDiscoveryPage', () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it('loads ranked candidates and renders side-by-side comparison', async () => {
    const mockCandidates = [
      {
        application_id: 'app-1',
        candidate_profile_id: 'prof-1',
        resume_id: null,
        status: 'screening',
        headline: 'Senior Python Engineer',
        years_experience: 6,
        skills: ['python', 'fastapi'],
        education: [],
        overall_score: 88,
        semantic_score: 0.85,
        required_skill_score: 1,
        preferred_skill_score: 0.5,
        experience_score: 1,
        matched_required_skills: ['python', 'fastapi'],
        matched_preferred_skills: [],
        missing_required_skills: [],
        missing_preferred_skills: ['docker'],
        relevant_projects: ['API Gateway'],
        explanation: 'Strong required skill alignment.',
      },
      {
        application_id: 'app-2',
        candidate_profile_id: 'prof-2',
        resume_id: null,
        status: 'applied',
        headline: 'Junior Developer',
        years_experience: 1,
        skills: ['python'],
        education: [],
        overall_score: 42,
        semantic_score: 0.4,
        required_skill_score: 0.5,
        preferred_skill_score: 0,
        experience_score: 0.3,
        matched_required_skills: ['python'],
        matched_preferred_skills: [],
        missing_required_skills: ['fastapi'],
        missing_preferred_skills: ['docker'],
        relevant_projects: [],
        explanation: 'Partial skill alignment.',
      },
    ];

    vi.spyOn(globalThis, 'fetch').mockImplementation(async (input) => {
      const url = String(input);
      if (url.endsWith('/api/v1/jobs')) {
        return new Response(JSON.stringify([{ id: 'job-1', title: 'Backend Engineer', status: 'published' }]), {
          status: 200,
          headers: { 'Content-Type': 'application/json' },
        });
      }
      if (url.includes('/discover-candidates')) {
        return new Response(
          JSON.stringify({
            job_id: 'job-1',
            job_title: 'Backend Engineer',
            total: 2,
            page: 1,
            page_size: 10,
            items: mockCandidates,
            fairness_notice: 'Protected attributes are excluded.',
          }),
          { status: 200, headers: { 'Content-Type': 'application/json' } },
        );
      }
      if (url.includes('/compare-candidates')) {
        return new Response(
          JSON.stringify({
            job_id: 'job-1',
            job_title: 'Backend Engineer',
            candidates: mockCandidates,
            fairness_notice: 'Final hiring decisions require human review.',
          }),
          { status: 200, headers: { 'Content-Type': 'application/json' } },
        );
      }
      return new Response('{}', { status: 404 });
    });

    render(
      <MemoryRouter>
        <CandidateDiscoveryPage />
      </MemoryRouter>,
    );

    expect(await screen.findByText('Senior Python Engineer')).toBeInTheDocument();
    expect(screen.getByText('88% Match')).toBeInTheDocument();
    expect(screen.getByText('Protected attributes are excluded.')).toBeInTheDocument();

    fireEvent.click(screen.getByLabelText('Select application app-1 for comparison'));
    fireEvent.click(screen.getByLabelText('Select application app-2 for comparison'));
    fireEvent.click(screen.getByRole('button', { name: /Compare Selected \(2\)/i }));

    await waitFor(() => {
      expect(screen.getByText('Side-by-Side Comparison')).toBeInTheDocument();
    });
    expect(screen.getByText('API Gateway')).toBeInTheDocument();
  });

  it('shows error banner when discovery API fails', async () => {
    vi.spyOn(globalThis, 'fetch').mockImplementation(async (input) => {
      const url = String(input);
      if (url.endsWith('/api/v1/jobs')) {
        return new Response(JSON.stringify([{ id: 'job-1', title: 'Backend Engineer', status: 'published' }]), {
          status: 200,
          headers: { 'Content-Type': 'application/json' },
        });
      }
      return new Response(JSON.stringify({ error: { message: 'Forbidden', code: 'forbidden' } }), {
        status: 403,
        headers: { 'Content-Type': 'application/json' },
      });
    });

    render(
      <MemoryRouter>
        <CandidateDiscoveryPage />
      </MemoryRouter>,
    );

    expect(await screen.findByRole('alert')).toBeInTheDocument();
  });
});
