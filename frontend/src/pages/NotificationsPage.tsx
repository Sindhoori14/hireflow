import { useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { Bell, CheckCheck } from 'lucide-react';
import { apiFetch } from '../lib/api';

interface NotificationItem {
  id: string;
  event_type: string;
  title: string;
  message: string;
  is_read: boolean;
  created_at: string;
}

export function NotificationsPage() {
  const qc = useQueryClient();
  const [unreadOnly, setUnreadOnly] = useState(false);
  const [actionError, setActionError] = useState<string | null>(null);

  const notesQuery = useQuery({
    queryKey: ['notifications', unreadOnly],
    queryFn: () =>
      apiFetch<NotificationItem[]>(`/notifications${unreadOnly ? '?unread_only=true' : ''}`),
  });

  const markReadMutation = useMutation({
    mutationFn: (id: string) => apiFetch(`/notifications/${id}/read`, { method: 'POST' }),
    onSuccess: () => {
      setActionError(null);
      qc.invalidateQueries({ queryKey: ['notifications'] });
    },
    onError: (err: Error) => setActionError(err.message),
  });

  const markAllMutation = useMutation({
    mutationFn: () => apiFetch('/notifications/read-all', { method: 'POST' }),
    onSuccess: () => {
      setActionError(null);
      qc.invalidateQueries({ queryKey: ['notifications'] });
    },
    onError: (err: Error) => setActionError(err.message),
  });

  const unreadCount = (notesQuery.data ?? []).filter((n) => !n.is_read).length;

  return (
    <section aria-labelledby="notifications-heading" className="max-w-3xl">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 id="notifications-heading" className="flex items-center gap-2 text-2xl font-bold text-slate-900">
            <Bell className="h-6 w-6 text-brand-600" aria-hidden="true" />
            Notifications
          </h1>
          <p className="mt-1 text-sm text-slate-600">
            Updates on application status changes, interviews, and hiring activity.
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <label className="inline-flex cursor-pointer items-center gap-2 rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs font-medium text-slate-700">
            <input
              type="checkbox"
              checked={unreadOnly}
              onChange={(e) => setUnreadOnly(e.target.checked)}
              className="rounded border-slate-300 text-brand-600"
            />
            Unread only
          </label>
          <button
            type="button"
            disabled={markAllMutation.isPending || unreadCount === 0}
            onClick={() => markAllMutation.mutate()}
            className="inline-flex items-center gap-1.5 rounded-lg bg-brand-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-brand-700 disabled:opacity-50"
          >
            <CheckCheck className="h-3.5 w-3.5" aria-hidden="true" />
            Mark all read
          </button>
        </div>
      </div>

      {actionError && (
        <div className="mt-4 rounded-lg border border-red-200 bg-red-50 p-3 text-sm text-red-700" role="alert">
          {actionError}
        </div>
      )}

      {notesQuery.isLoading && (
        <div className="mt-6 space-y-3" role="status">
          {[1, 2].map((i) => (
            <div key={i} className="h-20 animate-pulse rounded-xl border border-slate-200 bg-white" />
          ))}
        </div>
      )}

      {notesQuery.isError && (
        <div className="mt-6 rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-700" role="alert">
          Unable to load notifications. Please sign in and try again.
        </div>
      )}

      {notesQuery.data && notesQuery.data.length === 0 && (
        <div className="mt-6 rounded-xl border border-dashed border-slate-300 bg-white p-8 text-center text-sm text-slate-600">
          {unreadOnly ? 'You are all caught up — no unread notifications.' : 'No notifications yet.'}
        </div>
      )}

      {notesQuery.data && notesQuery.data.length > 0 && (
        <ul className="mt-6 space-y-3">
          {notesQuery.data.map((note) => (
            <li
              key={note.id}
              className={`rounded-xl border p-4 shadow-sm ${
                note.is_read ? 'border-slate-200 bg-white' : 'border-brand-200 bg-brand-50/40'
              }`}
            >
              <div className="flex flex-wrap items-start justify-between gap-2">
                <div>
                  <span className="inline-block rounded bg-slate-100 px-2 py-0.5 text-[10px] font-semibold uppercase tracking-wide text-slate-600">
                    {note.event_type.replace('_', ' ')}
                  </span>
                  <h2 className="mt-1 text-sm font-semibold text-slate-900">{note.title}</h2>
                  <p className="mt-0.5 text-sm text-slate-600">{note.message}</p>
                </div>
                <span className="text-xs text-slate-400">
                  {new Date(note.created_at).toLocaleString()}
                </span>
              </div>
              {!note.is_read && (
                <div className="mt-3">
                  <button
                    type="button"
                    disabled={markReadMutation.isPending}
                    onClick={() => markReadMutation.mutate(note.id)}
                    className="rounded-lg border border-slate-300 bg-white px-3 py-1 text-xs font-semibold text-slate-700 hover:bg-slate-50 disabled:opacity-60"
                  >
                    Mark as read
                  </button>
                </div>
              )}
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
