import { useCallback, useEffect, useState } from 'react';
import { History, MailPlus, Shield, Trash2, UserX } from 'lucide-react';
import { apiFetch } from '../lib/api';

interface MemberItem {
  id: string;
  user_id: string;
  role: string;
  is_active: boolean;
}

interface InvitationItem {
  id: string;
  email: string;
  role: string;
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

export function OrganizationAdminPanel({ orgId }: { orgId: string }) {
  const [members, setMembers] = useState<MemberItem[]>([]);
  const [invitations, setInvitations] = useState<InvitationItem[]>([]);
  const [auditLogs, setAuditLogs] = useState<AuditItem[]>([]);
  const [inviteEmail, setInviteEmail] = useState('');
  const [inviteRole, setInviteRole] = useState<'recruiter' | 'hiring_manager' | 'admin'>('recruiter');
  const [auditFilter, setAuditFilter] = useState('');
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
    if (!inviteEmail.trim()) return;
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
    }
  };

  const handleRevoke = async (invId: string) => {
    setMessage(null);
    setError(null);
    try {
      await apiFetch(`/organizations/${orgId}/invitations/${invId}`, { method: 'DELETE' });
      setMessage('Invitation revoked.');
      await loadAll();
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : 'Unable to revoke invitation');
    }
  };

  const handleDeactivate = async (memberId: string) => {
    setMessage(null);
    setError(null);
    try {
      await apiFetch(`/organizations/${orgId}/members/${memberId}/deactivate`, { method: 'POST' });
      setMessage('Member deactivated.');
      await loadAll();
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : 'Unable to deactivate member');
    }
  };

  return (
    <div className="space-y-6">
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
            onChange={(e) => setInviteRole(e.target.value as 'recruiter' | 'hiring_manager' | 'admin')}
            className="rounded-lg border border-slate-300 px-2.5 py-1.5 text-sm"
          >
            <option value="recruiter">Recruiter</option>
            <option value="hiring_manager">Hiring Manager</option>
            <option value="admin">Admin</option>
          </select>
          <button
            type="submit"
            className="inline-flex items-center gap-1 rounded-lg bg-brand-600 px-3 py-1.5 text-sm font-semibold text-white hover:bg-brand-700"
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
                  <li key={m.id} className="flex items-center justify-between py-2">
                    <span className="font-mono text-xs text-slate-700">{m.user_id.slice(0, 8)}</span>
                    <span className="rounded-full bg-slate-100 px-2 py-0.5 text-xs capitalize text-slate-700">{m.role}</span>
                    <button
                      type="button"
                      onClick={() => handleDeactivate(m.id)}
                      aria-label={`Deactivate member ${m.id}`}
                      className="rounded border border-slate-300 p-1 text-slate-600 hover:bg-slate-50"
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
                  <li key={inv.id} className="flex items-center justify-between py-2">
                    <span className="truncate text-xs text-slate-800">{inv.email}</span>
                    <span className="rounded-full bg-brand-50 px-2 py-0.5 text-xs capitalize text-brand-700">
                      {inv.expired ? 'Expired' : inv.role}
                    </span>
                    <button
                      type="button"
                      onClick={() => handleRevoke(inv.id)}
                      aria-label={`Revoke invitation ${inv.email}`}
                      className="rounded border border-slate-300 p-1 text-red-600 hover:bg-red-50"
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
