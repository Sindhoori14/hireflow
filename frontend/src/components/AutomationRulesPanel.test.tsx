import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { AutomationRulesPanel } from './AutomationRulesPanel';

describe('AutomationRulesPanel', () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it('lists rules, creates a new rule, and runs idempotent execution', async () => {
    let rules = [
      {
        id: 'rule-1',
        name: 'Alert Recruiter',
        trigger_type: 'application_submitted',
        action_type: 'notify_recruiter',
        is_enabled: true,
      },
    ];

    vi.spyOn(globalThis, 'fetch').mockImplementation(async (input, init) => {
      const url = String(input);
      if (url.endsWith('/automations') && init?.method === 'POST') {
        const body = JSON.parse(String(init.body));
        const created = { id: 'rule-2', ...body };
        rules = [...rules, created];
        return new Response(JSON.stringify(created), { status: 201, headers: { 'Content-Type': 'application/json' } });
      }
      if (url.includes('/automations/rule-1/execute') && init?.method === 'POST') {
        return new Response(JSON.stringify({ status: 'completed', duplicate_suppressed: false }), {
          status: 200,
          headers: { 'Content-Type': 'application/json' },
        });
      }
      if (url.endsWith('/automations')) {
        return new Response(JSON.stringify(rules), { status: 200, headers: { 'Content-Type': 'application/json' } });
      }
      if (url.includes('/automation-executions')) {
        return new Response(JSON.stringify([]), { status: 200, headers: { 'Content-Type': 'application/json' } });
      }
      return new Response('{}', { status: 404 });
    });

    render(<AutomationRulesPanel orgId="org-1" />);

    expect(await screen.findByText('Alert Recruiter')).toBeInTheDocument();

    fireEvent.change(screen.getByLabelText('Rule name'), { target: { value: 'SLA Reminder' } });
    fireEvent.click(screen.getByRole('button', { name: /Add rule/i }));
    await waitFor(() => {
      expect(screen.getByText('SLA Reminder')).toBeInTheDocument();
    });

    fireEvent.click(screen.getByRole('button', { name: 'Run Alert Recruiter' }));
    await waitFor(() => {
      expect(screen.getByText('Execution completed.')).toBeInTheDocument();
    });
  });
});
