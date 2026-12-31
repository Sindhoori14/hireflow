import { useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { apiFetch, type ApplicationHistoryItem, type ApplicationItem } from '../lib/api';

const TERMINAL_STATUSES = new Set(['hired', 'rejected', 'withdrawn']);

export function MyApplicationsPage() {
  const qc = useQueryClient();
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [actionError, setActionError] = useState<string | null>(null);

  const appsQuery = useQuery({
    queryKey: ['my-applications'],
    queryFn: () => apiFetch<ApplicationItem[]>('/applications/mine'),
  });

  const historyQuery = useQuery({
    queryKey: ['application-history', selectedId],
    queryFn: () => apiFetch<ApplicationHistoryItem[]>(`/applications/${selectedId}/history`),
    enabled: Boolean(selectedId),
  });

  const withdrawMutation = useMutation({
    mutationFn: (id: string) =>
      apiFetch<ApplicationItem>(`/applications/${id}/withdraw`, { method: 'POST' }),
    onSuccess: () => {
      setActionError(null);
      qc.invalidateQueries({ queryKey: ['my-applications'] });
      if (selectedId) {
        qc.invalidateQueries({ queryKey: ['application-history', selectedId] });
      }
    },
    onError: (err: Error) => {
      setActionError(err.message);
    },
  });

  return (
    <section aria-labelledby="my-apps-heading">
      <h1 id="my-apps-heading" className="text-2xl font-bold text-slate-900">
        My Applications
      </h1>
      <p className="mt-1 text-sm text-slate-600">
        Track application status history or withdraw active applications.
      </p>

      {actionError && (
        <div className="mt-4 rounded-lg border border-red-200 bg-red-50 p-3 text-sm text-red-700" role="alert">
          {actionError}
        </div>
      )}

      {appsQuery.isLoading && (
        <div className="mt-6 h-32 animate-pulse rounded-xl border border-slate-200 bg-white" role="status">
          <span className="sr-only">Loading applications...</span>
        </div>
      )}

      {appsQuery.isError && (
        <div className="mt-6 rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-700" role="alert">
          Unable to load your applications. Please sign in and try again.
        </div>
      )}

      {appsQuery.data && appsQuery.data.length === 0 && (
        <div className="mt-6 rounded-xl border border-dashed border-slate-300 bg-white p-8 text-center text-sm text-slate-600">
          You have not submitted any applications yet.
        </div>
      )}

      {appsQuery.data && appsQuery.data.length > 0 && (
        <div className="mt-6 space-y-4">
          {appsQuery.data.map((app) => {
            const canWithdraw = !TERMINAL_STATUSES.has(app.status);
            const isSelected = selectedId === app.id;
            return (
              <article key={app.id} className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div>
                    <p className="text-sm font-semibold text-slate-900">Job ID: {app.job_id}</p>
                    <p className="text-xs text-slate-500">
                      Submitted {new Date(app.created_at).toLocaleDateString()}
                    </p>
                  </div>
                  <span className="rounded-full bg-slate-100 px-3 py-1 text-xs font-semibold capitalize text-slate-700">
                    {app.status}
                  </span>
                </div>

                {app.rejection_reason && (
                  <p className="mt-2 text-xs text-red-700">Reason: {app.rejection_reason}</p>
                )}

                <div className="mt-4 flex flex-wrap gap-2">
                  <button
                    type="button"
                    onClick={() => setSelectedId(isSelected ? null : app.id)}
                    className="rounded-lg border border-slate-300 px-3 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-50"
                  >
                    {isSelected ? 'Hide history' : 'View history'}
                  </button>
                  {canWithdraw && (
                    <button
                      type="button"
                      disabled={withdrawMutation.isPending}
                      onClick={() => withdrawMutation.mutate(app.id)}
                      className="rounded-lg border border-red-200 bg-red-50 px-3 py-1.5 text-xs font-semibold text-red-700 hover:bg-red-100 disabled:opacity-60"
                    >
                      Withdraw
                    </button>
                  )}
                </div>

                {isSelected && (
                  <div className="mt-4 border-t border-slate-100 pt-3">
                    {historyQuery.isLoading && <p className="text-xs text-slate-500">Loading timeline...</p>}
                    {historyQuery.data && historyQuery.data.length > 0 && (
                      <ol className="space-y-2 text-xs text-slate-600">
                        {historyQuery.data.map((entry) => (
                          <li key={entry.id} className="flex flex-wrap justify-between gap-2">
                            <span>
                              {entry.from_status ? `${entry.from_status} → ` : ''}
                              <strong className="text-slate-900">{entry.to_status}</strong>
                              {entry.reason ? ` — ${entry.reason}` : ''}
                            </span>
                            <span className="text-slate-400">
                              {new Date(entry.created_at).toLocaleString()}
                            </span>
                          </li>
                        ))}
                      </ol>
                    )}
                  </div>
                )}
              </article>
            );
          })}
        </div>
      )}
    </section>
  );
}
