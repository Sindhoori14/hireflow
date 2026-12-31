import { useCallback, useEffect, useState } from 'react';
import { Play, Plus, Trash2, Zap } from 'lucide-react';
import { apiFetch } from '../lib/api';

interface AutomationRule {
  id: string;
  name: string;
  trigger_type: string;
  action_type: string;
  is_enabled: boolean;
}

interface AutomationExecution {
  id: string;
  rule_id: string;
  trigger_type: string;
  idempotency_key: string;
  status: string;
  created_at: string | null;
}

export function AutomationRulesPanel({ orgId }: { orgId: string }) {
  const [rules, setRules] = useState<AutomationRule[]>([]);
  const [executions, setExecutions] = useState<AutomationExecution[]>([]);
  const [name, setName] = useState('');
  const [triggerType, setTriggerType] = useState('application_submitted');
  const [actionType, setActionType] = useState('notify_recruiter');
  const [statusMsg, setStatusMsg] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    if (!orgId) return;
    try {
      const [r, ex] = await Promise.all([
        apiFetch<AutomationRule[]>(`/organizations/${orgId}/automations`),
        apiFetch<AutomationExecution[]>(`/organizations/${orgId}/automation-executions?limit=10`),
      ]);
      setRules(r);
      setExecutions(ex);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : 'Unable to load automations');
    }
  }, [orgId]);

  useEffect(() => {
    load();
  }, [load]);

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!name.trim()) return;
    setError(null);
    setStatusMsg(null);
    try {
      await apiFetch<AutomationRule>(`/organizations/${orgId}/automations`, {
        method: 'POST',
        body: JSON.stringify({
          name: name.trim(),
          trigger_type: triggerType,
          action_type: actionType,
          is_enabled: true,
        }),
      });
      setName('');
      setStatusMsg('Automation rule created.');
      await load();
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : 'Unable to create rule');
    }
  };

  const handleToggle = async (rule: AutomationRule) => {
    try {
      await apiFetch(`/organizations/${orgId}/automations/${rule.id}`, {
        method: 'PATCH',
        body: JSON.stringify({ is_enabled: !rule.is_enabled }),
      });
      await load();
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : 'Unable to update rule');
    }
  };

  const handleRun = async (rule: AutomationRule) => {
    try {
      const res = await apiFetch<{ status: string; duplicate_suppressed: boolean }>(
        `/organizations/${orgId}/automations/${rule.id}/execute`,
        {
          method: 'POST',
          body: JSON.stringify({ idempotency_key: `manual-${rule.id}-${new Date().toISOString().slice(0, 10)}` }),
        },
      );
      setStatusMsg(
        res.duplicate_suppressed
          ? 'Duplicate execution suppressed for today.'
          : `Execution ${res.status}.`,
      );
      await load();
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : 'Unable to execute rule');
    }
  };

  const handleDelete = async (ruleId: string) => {
    try {
      await apiFetch(`/organizations/${orgId}/automations/${ruleId}`, { method: 'DELETE' });
      await load();
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : 'Unable to delete rule');
    }
  };

  return (
    <section aria-label="Automation rules" className="rounded-xl border border-slate-200 bg-white p-5">
      <h2 className="flex items-center gap-2 text-lg font-semibold text-slate-900">
        <Zap className="h-5 w-5 text-brand-600" aria-hidden="true" />
        Workflow Automation Rules
      </h2>

      <form onSubmit={handleCreate} className="mt-3 grid gap-2 sm:grid-cols-4">
        <input
          type="text"
          aria-label="Rule name"
          placeholder="Rule name"
          value={name}
          onChange={(e) => setName(e.target.value)}
          className="rounded-lg border border-slate-300 px-3 py-1.5 text-sm"
        />
        <select
          aria-label="Trigger type"
          value={triggerType}
          onChange={(e) => setTriggerType(e.target.value)}
          className="rounded-lg border border-slate-300 px-2.5 py-1.5 text-sm"
        >
          <option value="application_submitted">Application submitted</option>
          <option value="application_status_changed">Status changed</option>
          <option value="interview_scheduled">Interview scheduled</option>
          <option value="sla_breach_detected">SLA breach detected</option>
        </select>
        <select
          aria-label="Action type"
          value={actionType}
          onChange={(e) => setActionType(e.target.value)}
          className="rounded-lg border border-slate-300 px-2.5 py-1.5 text-sm"
        >
          <option value="notify_recruiter">Notify recruiter</option>
          <option value="notify_candidate">Notify candidate</option>
          <option value="create_reminder">Create reminder</option>
          <option value="create_audit_event">Log audit event</option>
        </select>
        <button
          type="submit"
          className="inline-flex items-center justify-center gap-1 rounded-lg bg-brand-600 px-3 py-1.5 text-sm font-semibold text-white hover:bg-brand-700"
        >
          <Plus className="h-4 w-4" aria-hidden="true" />
          Add rule
        </button>
      </form>

      {error && <p role="alert" className="mt-2 text-xs text-red-700">{error}</p>}
      {statusMsg && <p role="status" className="mt-2 text-xs text-emerald-700">{statusMsg}</p>}

      {rules.length === 0 ? (
        <p className="mt-3 text-sm text-slate-500">No automation rules configured yet.</p>
      ) : (
        <ul className="mt-4 divide-y divide-slate-100 text-sm">
          {rules.map((r) => (
            <li key={r.id} className="flex flex-wrap items-center justify-between gap-2 py-2.5">
              <div>
                <span className="font-medium text-slate-900">{r.name}</span>
                <span className="ml-2 text-xs text-slate-500">
                  {r.trigger_type} → {r.action_type}
                </span>
              </div>
              <div className="flex items-center gap-2">
                <button
                  type="button"
                  onClick={() => handleToggle(r)}
                  className={`rounded-full px-2.5 py-0.5 text-xs font-medium ${
                    r.is_enabled ? 'bg-emerald-50 text-emerald-700' : 'bg-slate-100 text-slate-600'
                  }`}
                >
                  {r.is_enabled ? 'Enabled' : 'Disabled'}
                </button>
                <button
                  type="button"
                  onClick={() => handleRun(r)}
                  aria-label={`Run ${r.name}`}
                  className="rounded border border-slate-300 p-1 text-slate-600 hover:bg-slate-50"
                >
                  <Play className="h-3.5 w-3.5" aria-hidden="true" />
                </button>
                <button
                  type="button"
                  onClick={() => handleDelete(r.id)}
                  aria-label={`Delete ${r.name}`}
                  className="rounded border border-slate-300 p-1 text-red-600 hover:bg-red-50"
                >
                  <Trash2 className="h-3.5 w-3.5" aria-hidden="true" />
                </button>
              </div>
            </li>
          ))}
        </ul>
      )}

      {executions.length > 0 && (
        <div className="mt-4 border-t border-slate-100 pt-3">
          <h3 className="text-xs font-semibold uppercase text-slate-500">Recent Executions</h3>
          <ul className="mt-2 space-y-1 text-xs text-slate-600">
            {executions.slice(0, 5).map((ex) => (
              <li key={ex.id} className="flex items-center justify-between">
                <span className="font-mono">{ex.idempotency_key}</span>
                <span className="capitalize font-medium">{ex.status}</span>
              </li>
            ))}
          </ul>
        </div>
      )}
    </section>
  );
}
