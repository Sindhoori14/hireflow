import { useCallback, useEffect, useState } from 'react';
import { History, MailPlus, Save, Settings, Shield, Trash2, UserX } from 'lucide-react';
import { apiFetch } from '../lib/api';

type OrgRole = 'admin' | 'recruiter' | 'hiring_manager';

interface MemberItem {
  id: string;
  user_id: string;
  role: OrgRole;
  is_active: boolean;
}

interface InvitationItem {
  id: string;
  email: string;
  role: OrgRole;
  expires_at: string | null;
  expired: boolean;
}

interface AuditItem {
  id: string;
  action: string;
  actor_id: string | null;
  resource_type: string;
  resource_id: string | null;
  created_at: string;
}

interface OrgSettings {
  id: string;
  name: string;
  description: string | null;
  website: string | null;
  retention_days: number;
}

interface PendingConfirm {
  kind: 'deactivate' | 'revoke';
  id: string;
  label: string;
}

export function OrganizationAdminPanel({ orgId }: { orgId: string }) {
  const [members, setMembers] = useState<MemberItem[]>([]);
  const [invitations, setInvitations] = useState<InvitationItem[]>([]);
  const [auditLogs, setAuditLogs] = useState<AuditItem[]>([]);
  const [settings, setSettings] = useState<OrgSettings | null>(null);

  const [inviteEmail, setInviteEmail] = useState('');
  const [inviteRole, setInviteRole] = useState<OrgRole>('recruiter');
  const [auditFilter, setAuditFilter] = useState('');
  const [confirmAction, setConfirmAction] = useState<PendingConfirm | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const loadAll = useCallback(async () => {
    if (!orgId) return;
    setError(null);
    try {
      const m = await apiFetch<MemberItem[]>(`/organizations/${orgId}/members`);
      setMembers(m);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : 'Unable to load members');
    }
    try {
      const org = await apiFetch<OrgSettings>(`/organizations/${orgId}`);
      setSettings(org);
    } catch {
      setSettings(null);
    }
    try {
      const inv = await apiFetch<InvitationItem[]>(`/organizations/${orgId}/invitations`);
      setInvitations(inv);
    } catch {
      setInvitations([]);
    }
    try {
      const params = new URLSearchParams({ limit: '20' });
      if (auditFilter.trim()) params.set('action', auditFilter.trim());
      const logs = await apiFetch<AuditItem[]>(`/organizations/${orgId}/audit-logs?${params.toString()}`);
      setAuditLogs(logs);
    } catch {
      setAuditLogs([]);
    }
  }, [orgId, auditFilter]);

  useEffect(() => {
    loadAll();
  }, [loadAll]);

  const handleInvite = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!inviteEmail.trim() || submitting) return;
    setSubmitting(true);
    setMessage(null);
    setError(null);
    try {
      await apiFetch(`/organizations/${orgId}/invitations`, {
        method: 'POST',
        body: JSON.stringify({ email: inviteEmail.trim(), role: inviteRole }),
      });
      setInviteEmail('');
      setMessage('Invitation sent.');
      await loadAll();
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : 'Unable to send invitation');
    } finally {
      setSubmitting(false);
    }
  };

  const handleRoleChange = async (memberId: string, role: OrgRole) => {
    if (submitting) return;
    setSubmitting(true);
    setMessage(null);
    setError(null);
    try {
      await apiFetch(`/organizations/${orgId}/members/${memberId}`, {
        method: 'PATCH',
        body: JSON.stringify({ role }),
      });
      setMessage('Member role updated.');
      await loadAll();
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : 'Unable to update member role');
    } finally {
      setSubmitting(false);
    }
  };

  const handleConfirm = async () => {
    if (!confirmAction || submitting) return;
    setSubmitting(true);
    setMessage(null);
    setError(null);
    try {
      if (confirmAction.kind === 'revoke') {
        await apiFetch(`/organizations/${orgId}/invitations/${confirmAction.id}`, { method: 'DELETE' });
        setMessage('Invitation revoked.');
      } else {
        await apiFetch(`/organizations/${orgId}/members/${confirmAction.id}/deactivate`, { method: 'POST' });
        setMessage('Member deactivated.');
      }
      setConfirmAction(null);
      await loadAll();
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : 'Action failed');
    } finally {
      setSubmitting(false);
    }
  };

  const handleSaveSettings = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!settings || submitting) return;
    setSubmitting(true);
    setMessage(null);
    setError(null);
    try {
      const updated = await apiFetch<OrgSettings>(`/organizations/${orgId}`, {
        method: 'PATCH',
        body: JSON.stringify({
          name: settings.name.trim(),
          description: settings.description,
          website: settings.website,
          retention_days: Number(settings.retention_days),
        }),
      });
      setSettings(updated);
      setMessage('Organization settings saved.');
      await loadAll();
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : 'Unable to save organization settings');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="space-y-6">
      {confirmAction && (
        <div
          role="dialog"
          aria-modal="true"
          aria-label="Confirm destructive action"
          className="rounded-xl border border-amber-300 bg-amber-50 p-4 text-sm text-amber-900"
        >
          <p className="font-semibold">
            {confirmAction.kind === 'revoke'
              ? `Revoke invitation for ${confirmAction.label}?`
              : `Deactivate member ${confirmAction.label}?`}
          </p>
          <p className="mt-1 text-xs">
            {confirmAction.kind === 'revoke'
              ? 'This invitation link can no longer be accepted.'
              : 'This user will lose access to organization resources until reactivated.'}
          </p>
          <div className="mt-3 flex gap-2">
            <button
              type="button"
              disabled={submitting}
              onClick={handleConfirm}
              className="rounded-lg bg-red-600 px-3 py-1 text-xs font-semibold text-white hover:bg-red-700 disabled:opacity-50"
            >
              Confirm
            </button>
            <button
              type="button"
              disabled={submitting}
              onClick={() => setConfirmAction(null)}
              className="rounded-lg border border-slate-300 bg-white px-3 py-1 text-xs font-medium text-slate-700"
            >
              Cancel
            </button>
          </div>
        </div>
      )}

      <section aria-label="Organization members and invitations" className="rounded-xl border border-slate-200 bg-white p-5">
        <h2 className="flex items-center gap-2 text-lg font-semibold text-slate-900">
          <Shield className="h-5 w-5 text-brand-600" aria-hidden="true" />
          Members & Invitations
        </h2>

        {error && <p role="alert" className="mt-2 text-xs text-red-700">{error}</p>}
        {message && <p role="status" className="mt-2 text-xs text-emerald-700">{message}</p>}

        <form onSubmit={handleInvite} className="mt-3 flex flex-wrap gap-2">
          <input
            type="email"
            aria-label="Invite email"
            placeholder="teammate@company.com"
            value={inviteEmail}
            onChange={(e) => setInviteEmail(e.target.value)}
            className="min-w-[220px] flex-1 rounded-lg border border-slate-300 px-3 py-1.5 text-sm"
          />
          <select
            aria-label="Invite role"
            value={inviteRole}
            onChange={(e) => setInviteRole(e.target.value as OrgRole)}
            className="rounded-lg border border-slate-300 px-2.5 py-1.5 text-sm"
          >
            <option value="recruiter">Recruiter</option>
            <option value="hiring_manager">Hiring Manager</option>
            <option value="admin">Admin</option>
          </select>
          <button
            type="submit"
            disabled={submitting}
            className="inline-flex items-center gap-1 rounded-lg bg-brand-600 px-3 py-1.5 text-sm font-semibold text-white hover:bg-brand-700 disabled:opacity-50"
          >
            <MailPlus className="h-4 w-4" aria-hidden="true" />
            Invite
          </button>
        </form>

        <div className="mt-4 grid gap-4 md:grid-cols-2">
          <div>
            <h3 className="text-xs font-semibold uppercase text-slate-500">Active Members ({members.length})</h3>
            {members.length === 0 ? (
              <p className="mt-2 text-sm text-slate-500">No active members found.</p>
            ) : (
              <ul className="mt-2 divide-y divide-slate-100 text-sm">
                {members.map((m) => (
                  <li key={m.id} className="flex items-center justify-between gap-2 py-2">
                    <span className="font-mono text-xs text-slate-700">{m.user_id.slice(0, 8)}</span>
                    <select
                      aria-label={`Role for member ${m.id}`}
                      value={m.role}
                      disabled={submitting}
                      onChange={(e) => handleRoleChange(m.id, e.target.value as OrgRole)}
                      className="rounded border border-slate-300 px-2 py-0.5 text-xs text-slate-700"
                    >
                      <option value="admin">Admin</option>
                      <option value="recruiter">Recruiter</option>
                      <option value="hiring_manager">Hiring Manager</option>
                    </select>
                    <button
                      type="button"
                      disabled={submitting}
                      onClick={() => setConfirmAction({ kind: 'deactivate', id: m.id, label: m.user_id.slice(0, 8) })}
                      aria-label={`Deactivate member ${m.id}`}
                      className="rounded border border-slate-300 p-1 text-slate-600 hover:bg-slate-50 disabled:opacity-50"
                    >
                      <UserX className="h-3.5 w-3.5" aria-hidden="true" />
                    </button>
                  </li>
                ))}
              </ul>
            )}
          </div>

          <div>
            <h3 className="text-xs font-semibold uppercase text-slate-500">Pending Invitations ({invitations.length})</h3>
            {invitations.length === 0 ? (
              <p className="mt-2 text-sm text-slate-500">No pending invitations.</p>
            ) : (
              <ul className="mt-2 divide-y divide-slate-100 text-sm">
                {invitations.map((inv) => (
                  <li key={inv.id} className="flex items-center justify-between gap-2 py-2">
                    <span className="truncate text-xs text-slate-800">{inv.email}</span>
                    <span className="rounded-full bg-brand-50 px-2 py-0.5 text-xs capitalize text-brand-700">
                      {inv.expired ? 'Expired' : inv.role}
                    </span>
                    <button
                      type="button"
                      disabled={submitting}
                      onClick={() => setConfirmAction({ kind: 'revoke', id: inv.id, label: inv.email })}
                      aria-label={`Revoke invitation ${inv.email}`}
                      className="rounded border border-slate-300 p-1 text-red-600 hover:bg-red-50 disabled:opacity-50"
                    >
                      <Trash2 className="h-3.5 w-3.5" aria-hidden="true" />
                    </button>
                  </li>
                ))}
              </ul>
            )}
          </div>
        </div>
      </section>

      {settings && (
        <section aria-label="Organization settings" className="rounded-xl border border-slate-200 bg-white p-5">
          <h2 className="flex items-center gap-2 text-lg font-semibold text-slate-900">
            <Settings className="h-5 w-5 text-brand-600" aria-hidden="true" />
            Organization Settings
          </h2>
          <form onSubmit={handleSaveSettings} className="mt-3 grid gap-3 sm:grid-cols-2">
            <label className="text-xs font-medium text-slate-600">
              Organization Name
              <input
                type="text"
                value={settings.name}
                onChange={(e) => setSettings({ ...settings, name: e.target.value })}
                className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-1.5 text-sm text-slate-900"
              />
            </label>
            <label className="text-xs font-medium text-slate-600">
              Retention Days
              <input
                type="number"
                min={30}
                max={3650}
                value={settings.retention_days}
                onChange={(e) => setSettings({ ...settings, retention_days: Number(e.target.value) })}
                className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-1.5 text-sm text-slate-900"
              />
            </label>
            <label className="text-xs font-medium text-slate-600 sm:col-span-2">
              Description
              <input
                type="text"
                value={settings.description ?? ''}
                onChange={(e) => setSettings({ ...settings, description: e.target.value })}
                className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-1.5 text-sm text-slate-900"
              />
            </label>
            <div className="sm:col-span-2">
              <button
                type="submit"
                disabled={submitting}
                className="inline-flex items-center gap-1.5 rounded-lg bg-brand-600 px-4 py-1.5 text-sm font-semibold text-white hover:bg-brand-700 disabled:opacity-50"
              >
                <Save className="h-4 w-4" aria-hidden="true" />
                Save settings
              </button>
            </div>
          </form>
        </section>
      )}

      <section aria-label="Organization audit history" className="rounded-xl border border-slate-200 bg-white p-5">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h2 className="flex items-center gap-2 text-lg font-semibold text-slate-900">
            <History className="h-5 w-5 text-brand-600" aria-hidden="true" />
            Audit History
          </h2>
          <input
            type="text"
            aria-label="Filter audit action"
            placeholder="Filter by action"
            value={auditFilter}
            onChange={(e) => setAuditFilter(e.target.value)}
            className="rounded-lg border border-slate-300 px-2.5 py-1 text-xs"
          />
        </div>
        {auditLogs.length === 0 ? (
          <p className="mt-3 text-sm text-slate-500">No audit events recorded for this filter.</p>
        ) : (
          <ul className="mt-3 divide-y divide-slate-100 text-xs">
            {auditLogs.map((log) => (
              <li key={log.id} className="flex flex-wrap items-center justify-between gap-2 py-2">
                <span className="font-semibold text-slate-800">{log.action}</span>
                <span className="text-slate-500">{log.resource_type}</span>
                <span className="font-mono text-slate-400">{new Date(log.created_at).toLocaleString()}</span>
              </li>
            ))}
          </ul>
        )}
      </section>
    </div>
  );
}
