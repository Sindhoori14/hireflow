import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { InterviewsPage } from './InterviewsPage';

function renderInterviews() {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={qc}>
      <MemoryRouter>
        <InterviewsPage />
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

describe('InterviewsPage', () => {
  it('hides cancel action for candidates and shows schedule details', async () => {
    localStorage.setItem(
      'hireflow_user',
      JSON.stringify({ id: 'c1', email: 'c@example.com', full_name: 'Cand', role: 'candidate' }),
    );
    vi.spyOn(globalThis, 'fetch').mockResolvedValueOnce(
      new Response(
        JSON.stringify([
          {
            id: 'iv-1',
            application_id: 'app-1',
            title: 'Technical Screen',
            interview_type: 'technical',
            scheduled_at: '2027-01-05T10:00:00Z',
            duration_minutes: 60,
            meeting_link: 'https://meet.example.com/abc',
            location: null,
            status: 'scheduled',
          },
        ]),
        { status: 200, headers: { 'Content-Type': 'application/json' } },
      ),
    );

    renderInterviews();
    await waitFor(() => {
      expect(screen.getByText('Technical Screen')).toBeInTheDocument();
    });
    expect(screen.getByRole('link', { name: /join meeting/i })).toHaveAttribute(
      'href',
      'https://meet.example.com/abc',
    );
    expect(screen.queryByRole('button', { name: /cancel interview/i })).not.toBeInTheDocument();
  });

  it('allows recruiters to cancel a scheduled interview', async () => {
    localStorage.setItem(
      'hireflow_user',
      JSON.stringify({ id: 'r1', email: 'r@example.com', full_name: 'Rec', role: 'recruiter' }),
    );
    const fetchMock = vi.spyOn(globalThis, 'fetch').mockImplementation(async (input, init) => {
      const url = String(input);
      if (url.endsWith('/interviews/mine')) {
        return new Response(
          JSON.stringify([
            {
              id: 'iv-2',
              application_id: 'app-2',
              title: 'System Design',
              interview_type: 'system_design',
              scheduled_at: '2027-01-06T12:00:00Z',
              duration_minutes: 60,
              meeting_link: null,
              location: 'Room 4B',
              status: 'scheduled',
            },
          ]),
          { status: 200, headers: { 'Content-Type': 'application/json' } },
        );
      }
      if (url.endsWith('/interviews/iv-2/cancel') && init?.method === 'POST') {
        return new Response(JSON.stringify({ id: 'iv-2', status: 'cancelled' }), { status: 200 });
      }
      return new Response('[]', { status: 200 });
    });

    renderInterviews();
    await waitFor(() => {
      expect(screen.getByText('System Design')).toBeInTheDocument();
    });
    await userEvent.click(screen.getByRole('button', { name: /cancel interview/i }));
    await waitFor(() => {
      expect(fetchMock).toHaveBeenCalledWith(
        expect.stringMatching(/\/interviews\/iv-2\/cancel$/),
        expect.objectContaining({ method: 'POST' }),
      );
    });
  });
});
