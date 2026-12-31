import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { JobsPage } from './JobsPage';

afterEach(() => {
  vi.restoreAllMocks();
});

describe('JobsPage', () => {
  it('renders fetched job cards with links to job details', async () => {
    vi.spyOn(globalThis, 'fetch').mockResolvedValueOnce(
      new Response(
        JSON.stringify({
          total: 1,
          items: [
            {
              id: 'job-123',
              title: 'Senior Python Engineer',
              description: 'Build reliable APIs.',
              category: 'Engineering',
              employment_type: 'full_time',
              experience_level: 'senior',
              location: 'Remote',
              is_remote: true,
              salary_min: 120000,
              salary_max: 160000,
              currency: 'USD',
              status: 'published',
            },
          ],
        }),
        { status: 200, headers: { 'Content-Type': 'application/json' } },
      ),
    );

    const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
    render(
      <QueryClientProvider client={qc}>
        <MemoryRouter>
          <JobsPage />
        </MemoryRouter>
      </QueryClientProvider>,
    );

    await waitFor(() => {
      expect(screen.getByRole('link', { name: /senior python engineer/i })).toHaveAttribute(
        'href',
        '/jobs/job-123',
      );
    });
  });

  it('shows an error alert when the jobs API fails', async () => {
    vi.spyOn(globalThis, 'fetch').mockResolvedValueOnce(
      new Response(JSON.stringify({ error: { message: 'boom' } }), { status: 500 }),
    );
    const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
    render(
      <QueryClientProvider client={qc}>
        <MemoryRouter>
          <JobsPage />
        </MemoryRouter>
      </QueryClientProvider>,
    );

    await waitFor(() => {
      expect(screen.getByRole('alert')).toHaveTextContent(/unable to load jobs/i);
    });
  });
});
