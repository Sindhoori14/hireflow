import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { PipelineBoardPage } from './PipelineBoardPage';

function renderPipeline(jobId = 'job-1') {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={qc}>
      <MemoryRouter initialEntries={[`/jobs/${jobId}/pipeline`]}>
        <Routes>
          <Route path="/jobs/:jobId/pipeline" element={<PipelineBoardPage />} />
        </Routes>
      </MemoryRouter>
    </QueryClientProvider>,
  );
}

beforeEach(() => {
  localStorage.clear();
});

afterEach(() => {
  vi.restoreAllMocks();
});

describe('PipelineBoardPage', () => {
  it('blocks candidate accounts from viewing the pipeline board', () => {
    localStorage.setItem(
      'hireflow_user',
      JSON.stringify({ id: 'u1', email: 'c@example.com', full_name: 'Cand', role: 'candidate' }),
    );
    renderPipeline();
    expect(screen.getByRole('alert')).toHaveTextContent(/recruiter, hiring manager, or admin access/i);
  });

  it('renders grouped candidates, blocks terminal moves, and moves an active candidate', async () => {
    localStorage.setItem(
      'hireflow_user',
      JSON.stringify({ id: 'r1', email: 'r@example.com', full_name: 'Rec', role: 'recruiter' }),
    );
    const fetchMock = vi.spyOn(globalThis, 'fetch').mockImplementation(async (input, init) => {
      const url = String(input);
      if (url.endsWith('/jobs/job-1/pipeline')) {
        return new Response(
          JSON.stringify({
            job_id: 'job-1',
            job_title: 'Staff Engineer',
            total: 2,
            stages: {
              applied: [
                {
                  application_id: 'app-active-1',
                  candidate_profile_id: 'cand-1',
                  status: 'applied',
                  created_at: '2026-12-30T10:00:00Z',
                },
              ],
              screening: [],
              shortlisted: [],
              interview: [],
              offer: [],
              hired: [
                {
                  application_id: 'app-hired-2',
                  candidate_profile_id: 'cand-2',
                  status: 'hired',
                  created_at: '2026-12-29T10:00:00Z',
                },
              ],
              rejected: [],
            },
          }),
          { status: 200, headers: { 'Content-Type': 'application/json' } },
        );
      }
      if (url.endsWith('/applications/app-active-1/status') && init?.method === 'PATCH') {
        return new Response(JSON.stringify({ id: 'app-active-1', status: 'shortlisted' }), {
          status: 200,
          headers: { 'Content-Type': 'application/json' },
        });
      }
      return new Response('{}', { status: 200, headers: { 'Content-Type': 'application/json' } });
    });

    renderPipeline();

    await waitFor(() => {
      expect(screen.getByText(/staff engineer — pipeline/i)).toBeInTheDocument();
    });
    expect(screen.getByText(/terminal stage/i)).toBeInTheDocument();

    await userEvent.selectOptions(
      screen.getByLabelText(/move application app-active-1 to stage/i),
      'shortlisted',
    );
    await userEvent.click(screen.getByRole('button', { name: /move candidate/i }));

    await waitFor(() => {
      expect(fetchMock).toHaveBeenCalledWith(
        expect.stringMatching(/\/applications\/app-active-1\/status$/),
        expect.objectContaining({ method: 'PATCH' }),
      );
    });
  });

  it('shows validation error when rejecting without a 3-character reason', async () => {
    localStorage.setItem(
      'hireflow_user',
      JSON.stringify({ id: 'r1', email: 'r@example.com', full_name: 'Rec', role: 'recruiter' }),
    );
    vi.spyOn(globalThis, 'fetch').mockResolvedValueOnce(
      new Response(
        JSON.stringify({
          job_id: 'job-1',
          job_title: 'QA Engineer',
          total: 1,
          stages: {
            applied: [
              {
                application_id: 'app-rej-1',
                candidate_profile_id: 'cand-3',
                status: 'applied',
                created_at: '2026-12-30T10:00:00Z',
              },
            ],
            screening: [],
            shortlisted: [],
            interview: [],
            offer: [],
            hired: [],
            rejected: [],
          },
        }),
        { status: 200, headers: { 'Content-Type': 'application/json' } },
      ),
    );

    renderPipeline();
    await waitFor(() => {
      expect(screen.getByText(/qa engineer — pipeline/i)).toBeInTheDocument();
    });

    await userEvent.selectOptions(
      screen.getByLabelText(/move application app-rej-1 to stage/i),
      'rejected',
    );
    await userEvent.click(screen.getByRole('button', { name: /move candidate/i }));

    expect(screen.getByRole('alert')).toHaveTextContent(/at least 3 characters/i);
  });
});
