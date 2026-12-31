import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { AnalyticsDashboardPage } from './AnalyticsDashboardPage';

function renderAnalytics() {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={qc}>
      <MemoryRouter>
        <AnalyticsDashboardPage />
      </MemoryRouter>
    </QueryClientProvider>,
  );
}

beforeEach(() => {
  localStorage.clear();
  class ResizeObserverStub {
    observe() {}
    unobserve() {}
    disconnect() {}
  }
  vi.stubGlobal('ResizeObserver', ResizeObserverStub);
});

afterEach(() => {
  vi.restoreAllMocks();
  vi.unstubAllGlobals();
});

describe('AnalyticsDashboardPage', () => {
  it('blocks candidate accounts from viewing analytics', () => {
    localStorage.setItem(
      'hireflow_user',
      JSON.stringify({ id: 'c1', email: 'c@example.com', full_name: 'Cand', role: 'candidate' }),
    );
    renderAnalytics();
    expect(screen.getByRole('alert')).toHaveTextContent(/recruiter, hiring manager, or admin access/i);
  });

  it('renders KPI metrics, funnel table, and time-to-hire for recruiters', async () => {
    localStorage.setItem(
      'hireflow_user',
      JSON.stringify({ id: 'r1', email: 'r@example.com', full_name: 'Rec', role: 'recruiter' }),
    );
    vi.spyOn(globalThis, 'fetch').mockImplementation(async (input) => {
      const url = String(input);
      if (url.endsWith('/analytics/dashboard')) {
        return new Response(
          JSON.stringify({
            open_jobs: 3,
            total_applications: 10,
            shortlisted: 4,
            scheduled_interviews: 2,
            hires: 2,
          }),
          { status: 200, headers: { 'Content-Type': 'application/json' } },
        );
      }
      if (url.endsWith('/analytics/funnel')) {
        return new Response(
          JSON.stringify({
            total: 10,
            stages: { applied: 4, screening: 2, shortlisted: 2, interview: 0, offer: 0, hired: 2, rejected: 0 },
          }),
          { status: 200, headers: { 'Content-Type': 'application/json' } },
        );
      }
      if (url.endsWith('/analytics/time-to-hire')) {
        return new Response(JSON.stringify({ average_days: 14.5, hired_count: 2 }), {
          status: 200,
          headers: { 'Content-Type': 'application/json' },
        });
      }
      return new Response('{}', { status: 404 });
    });

    renderAnalytics();

    await waitFor(() => {
      expect(screen.getByText(/14.5 days/i)).toBeInTheDocument();
    });
    expect(screen.getByText(/20.0%/i)).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /export csv/i })).toBeInTheDocument();
    expect(screen.getByText(/hiring funnel breakdown/i)).toBeInTheDocument();
  });

  it('shows an error alert when analytics API requests fail', async () => {
    localStorage.setItem(
      'hireflow_user',
      JSON.stringify({ id: 'a1', email: 'a@example.com', full_name: 'Admin', role: 'admin' }),
    );
    vi.spyOn(globalThis, 'fetch').mockResolvedValue(new Response('{}', { status: 500 }));
    renderAnalytics();
    await waitFor(() => {
      expect(screen.getByRole('alert')).toHaveTextContent(/unable to load analytics metrics/i);
    });
  });
});
