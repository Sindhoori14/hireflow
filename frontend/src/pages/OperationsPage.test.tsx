import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { OperationsPage } from './OperationsPage';

describe('OperationsPage', () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it('renders org overview, overdue SLA items, and triggers alerts', async () => {
    vi.spyOn(globalThis, 'fetch').mockImplementation(async (input, init) => {
      const url = String(input);
      if (url.includes('/analytics/sla/notify-breaches') && init?.method === 'POST') {
        return new Response(JSON.stringify({ overdue_count: 1, notifications_sent: 1 }), {
          status: 200,
          headers: { 'Content-Type': 'application/json' },
        });
      }
      if (url.includes('/analytics/sla')) {
        return new Response(
          JSON.stringify({
            review_sla_hours: 48,
            stage_sla_hours: 120,
            overdue_count: 1,
            average_days_in_active_pipeline: 3.5,
            stage_overdue_counts: { applied: 1 },
            overdue_applications: [
              {
                application_id: 'app-overdue-1',
                job_id: 'job-1',
                status: 'applied',
                hours_in_stage: 72.4,
                sla_threshold_hours: 48,
              },
            ],
          }),
          { status: 200, headers: { 'Content-Type': 'application/json' } },
        );
      }
      if (url.endsWith('/organizations')) {
        return new Response(JSON.stringify([{ id: 'org-1', name: 'Acme Hiring' }]), {
          status: 200,
          headers: { 'Content-Type': 'application/json' },
        });
      }
      if (url.includes('/organizations/org-1/overview')) {
        return new Response(
          JSON.stringify({
            organization_id: 'org-1',
            name: 'Acme Hiring',
            active_members: 4,
            open_jobs: 2,
            draft_jobs: 1,
            total_applications: 12,
            scheduled_interviews: 3,
            audit_events: 18,
          }),
          { status: 200, headers: { 'Content-Type': 'application/json' } },
        );
      }
      if (url.endsWith('/jobs')) {
        return new Response(JSON.stringify([{ id: 'job-1', title: 'Platform Engineer', status: 'published' }]), {
          status: 200,
          headers: { 'Content-Type': 'application/json' },
        });
      }
      return new Response('{}', { status: 404 });
    });

    render(
      <MemoryRouter>
        <OperationsPage />
      </MemoryRouter>,
    );

    expect(await screen.findByText('Acme Hiring Overview')).toBeInTheDocument();
    expect(screen.getByText('app-overdue-1')).toBeInTheDocument();
    expect(screen.getByText('Platform Engineer')).toBeInTheDocument();

    fireEvent.click(screen.getByRole('button', { name: /Send SLA Alerts/i }));
    await waitFor(() => {
      expect(screen.getByText(/Processed 1 overdue applications/i)).toBeInTheDocument();
    });
  });
});
