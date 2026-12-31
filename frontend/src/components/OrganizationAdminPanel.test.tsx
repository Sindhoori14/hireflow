import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { OrganizationAdminPanel } from './OrganizationAdminPanel';

describe('OrganizationAdminPanel', () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it('loads members, settings, invitations, and audit logs, and confirms destructive revoke', async () => {
    let invites = [
      { id: 'inv-1', email: 'existing@example.com', role: 'recruiter', expires_at: null, expired: false },
    ];
    let org = {
      id: 'org-1',
      name: 'Acme Hiring',
      description: 'Original',
      website: null,
      retention_days: 365,
    };

    vi.spyOn(globalThis, 'fetch').mockImplementation(async (input, init) => {
      const url = String(input);
      if (url.endsWith('/organizations/org-1') && init?.method === 'PATCH') {
        org = { ...org, ...JSON.parse(String(init.body)) };
        return new Response(JSON.stringify(org), { status: 200, headers: { 'Content-Type': 'application/json' } });
      }
      if (url.endsWith('/organizations/org-1')) {
        return new Response(JSON.stringify(org), { status: 200, headers: { 'Content-Type': 'application/json' } });
      }
      if (url.endsWith('/members')) {
        return new Response(
          JSON.stringify([{ id: 'm-1', user_id: 'user-12345678', role: 'admin', is_active: true }]),
          { status: 200, headers: { 'Content-Type': 'application/json' } },
        );
      }
      if (url.includes('/invitations/inv-1') && init?.method === 'DELETE') {
        invites = [];
        return new Response(null, { status: 204 });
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
    expect(screen.getByDisplayValue('Acme Hiring')).toBeInTheDocument();

    // Destructive revoke opens confirmation dialog first
    fireEvent.click(screen.getByLabelText('Revoke invitation existing@example.com'));
    expect(screen.getByRole('dialog')).toBeInTheDocument();
    fireEvent.click(screen.getByRole('button', { name: 'Confirm' }));
    await waitFor(() => {
      expect(screen.getByText('Invitation revoked.')).toBeInTheDocument();
    });

    // Save organization settings
    fireEvent.change(screen.getByDisplayValue('Acme Hiring'), { target: { value: 'Acme Talent' } });
    fireEvent.click(screen.getByRole('button', { name: /Save settings/i }));
    await waitFor(() => {
      expect(screen.getByText('Organization settings saved.')).toBeInTheDocument();
    });
  });
});
