import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { OrganizationAdminPanel } from './OrganizationAdminPanel';

describe('OrganizationAdminPanel', () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it('loads members, invitations, and audit logs, and sends an invite', async () => {
    let invites = [
      { id: 'inv-1', email: 'existing@example.com', role: 'recruiter', expires_at: null, expired: false },
    ];

    vi.spyOn(globalThis, 'fetch').mockImplementation(async (input, init) => {
      const url = String(input);
      if (url.endsWith('/members')) {
        return new Response(
          JSON.stringify([{ id: 'm-1', user_id: 'user-12345678', role: 'admin', is_active: true }]),
          { status: 200, headers: { 'Content-Type': 'application/json' } },
        );
      }
      if (url.endsWith('/invitations') && init?.method === 'POST') {
        const body = JSON.parse(String(init.body));
        invites = [...invites, { id: 'inv-2', email: body.email, role: body.role, expires_at: null, expired: false }];
        return new Response(JSON.stringify({ id: 'inv-2', ...body, status: 'invited' }), {
          status: 201,
          headers: { 'Content-Type': 'application/json' },
        });
      }
      if (url.endsWith('/invitations')) {
        return new Response(JSON.stringify(invites), {
          status: 200,
          headers: { 'Content-Type': 'application/json' },
        });
      }
      if (url.includes('/audit-logs')) {
        return new Response(
          JSON.stringify([
            {
              id: 'a-1',
              action: 'automation.created',
              actor_id: 'user-12345678',
              resource_type: 'automation_rule',
              resource_id: 'r-1',
              created_at: '2026-12-31T09:00:00Z',
            },
          ]),
          { status: 200, headers: { 'Content-Type': 'application/json' } },
        );
      }
      return new Response('{}', { status: 404 });
    });

    render(<OrganizationAdminPanel orgId="org-1" />);

    expect(await screen.findByText('existing@example.com')).toBeInTheDocument();
    expect(screen.getByText('automation.created')).toBeInTheDocument();

    fireEvent.change(screen.getByLabelText('Invite email'), { target: { value: 'new@example.com' } });
    fireEvent.click(screen.getByRole('button', { name: /Invite/i }));

    await waitFor(() => {
      expect(screen.getByText('new@example.com')).toBeInTheDocument();
    });
  });
});
