import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { NotificationsPage } from './NotificationsPage';

function renderNotifications() {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={qc}>
      <MemoryRouter>
        <NotificationsPage />
      </MemoryRouter>
    </QueryClientProvider>,
  );
}

afterEach(() => {
  vi.restoreAllMocks();
});

describe('NotificationsPage', () => {
  it('renders notifications and supports mark-read and mark-all-read actions', async () => {
    const fetchMock = vi.spyOn(globalThis, 'fetch').mockImplementation(async (input, init) => {
      const url = String(input);
      if (url.endsWith('/notifications') && (!init?.method || init.method === 'GET')) {
        return new Response(
          JSON.stringify([
            {
              id: 'n-1',
              event_type: 'application_status',
              title: 'Shortlisted',
              message: 'Your application was shortlisted.',
              is_read: false,
              created_at: '2026-12-31T08:00:00Z',
            },
          ]),
          { status: 200, headers: { 'Content-Type': 'application/json' } },
        );
      }
      if (url.endsWith('/notifications/n-1/read') && init?.method === 'POST') {
        return new Response(JSON.stringify({ id: 'n-1', is_read: true }), { status: 200 });
      }
      if (url.endsWith('/notifications/read-all') && init?.method === 'POST') {
        return new Response(JSON.stringify({ updated: 1 }), { status: 200 });
      }
      return new Response('[]', { status: 200 });
    });

    renderNotifications();
    await waitFor(() => {
      expect(screen.getByText('Shortlisted')).toBeInTheDocument();
    });

    await userEvent.click(screen.getByRole('button', { name: /mark as read/i }));
    await waitFor(() => {
      expect(fetchMock).toHaveBeenCalledWith(
        expect.stringMatching(/\/notifications\/n-1\/read$/),
        expect.objectContaining({ method: 'POST' }),
      );
    });

    await userEvent.click(screen.getByRole('button', { name: /mark all read/i }));
    await waitFor(() => {
      expect(fetchMock).toHaveBeenCalledWith(
        expect.stringMatching(/\/notifications\/read-all$/),
        expect.objectContaining({ method: 'POST' }),
      );
    });
  });

  it('shows empty state when no notifications exist', async () => {
    vi.spyOn(globalThis, 'fetch').mockResolvedValueOnce(
      new Response('[]', { status: 200, headers: { 'Content-Type': 'application/json' } }),
    );
    renderNotifications();
    await waitFor(() => {
      expect(screen.getByText(/no notifications yet/i)).toBeInTheDocument();
    });
  });
});
