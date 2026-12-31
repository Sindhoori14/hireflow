import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { MyApplicationsPage } from './MyApplicationsPage';

afterEach(() => {
  vi.restoreAllMocks();
});

describe('MyApplicationsPage', () => {
  it('lists applications and allows withdrawing an active one', async () => {
    const fetchMock = vi.spyOn(globalThis, 'fetch').mockImplementation(async (input, init) => {
      const url = String(input);
      if (url.endsWith('/applications/mine')) {
        return new Response(
          JSON.stringify([
            {
              id: 'app-1',
              job_id: 'job-99',
              status: 'applied',
              cover_letter: null,
              rejection_reason: null,
              created_at: '2026-12-30T10:00:00Z',
            },
          ]),
          { status: 200, headers: { 'Content-Type': 'application/json' } },
        );
      }
      if (url.endsWith('/applications/app-1/withdraw') && init?.method === 'POST') {
        return new Response(
          JSON.stringify({
            id: 'app-1',
            job_id: 'job-99',
            status: 'withdrawn',
            cover_letter: null,
            rejection_reason: null,
            created_at: '2026-12-30T10:00:00Z',
          }),
          { status: 200, headers: { 'Content-Type': 'application/json' } },
        );
      }
      return new Response('[]', { status: 200, headers: { 'Content-Type': 'application/json' } });
    });

    const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
    render(
      <QueryClientProvider client={qc}>
        <MemoryRouter>
          <MyApplicationsPage />
        </MemoryRouter>
      </QueryClientProvider>,
    );

    await waitFor(() => {
      expect(screen.getByText(/job id: job-99/i)).toBeInTheDocument();
    });

    await userEvent.click(screen.getByRole('button', { name: /withdraw/i }));
    await waitFor(() => {
      expect(fetchMock).toHaveBeenCalledWith(
        expect.stringMatching(/\/applications\/app-1\/withdraw$/),
        expect.objectContaining({ method: 'POST' }),
      );
    });
  });
});
