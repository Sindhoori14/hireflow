import { useEffect } from 'react';
import { Link, Outlet, useNavigate } from 'react-router-dom';
import { Briefcase, LogOut } from 'lucide-react';
import { AUTH_EXPIRED_EVENT, clearAuthTokens, getToken, type AuthUser } from '../lib/api';

export function Layout() {
  const navigate = useNavigate();
  const loggedIn = Boolean(getToken());
  let user: AuthUser | null = null;
  try {
    const raw = localStorage.getItem('hireflow_user');
    user = raw ? (JSON.parse(raw) as AuthUser) : null;
  } catch {
    user = null;
  }
  const isStaff = Boolean(user && user.role !== 'candidate');

  useEffect(() => {
    const onExpired = () => {
      localStorage.removeItem('hireflow_user');
      navigate('/login');
    };
    window.addEventListener(AUTH_EXPIRED_EVENT, onExpired);
    return () => window.removeEventListener(AUTH_EXPIRED_EVENT, onExpired);
  }, [navigate]);

  const handleLogout = () => {
    clearAuthTokens();
    localStorage.removeItem('hireflow_user');
    window.location.href = '/';
  };

  return (
    <div className="min-h-screen bg-slate-50 text-slate-900">
      <a
        href="#main-content"
        className="sr-only focus:not-sr-only focus:fixed focus:left-3 focus:top-3 focus:z-50 focus:rounded focus:bg-brand-600 focus:px-3 focus:py-2 focus:text-white"
      >
        Skip to main content
      </a>
      <header className="sticky top-0 z-20 border-b border-slate-200 bg-white/95 backdrop-blur">
        <div className="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-3 px-4 py-3 sm:px-6">
          <Link to="/" className="flex items-center gap-2 text-lg font-bold text-slate-900">
            <Briefcase className="h-5 w-5 text-brand-600" aria-hidden="true" />
            HireFlow
          </Link>
          <nav aria-label="Primary" className="flex flex-wrap items-center gap-4 text-sm font-medium text-slate-600">
            <Link to="/jobs" className="hover:text-slate-900">Jobs</Link>
            {loggedIn ? (
              <>
                <Link to="/dashboard" className="hover:text-slate-900">Dashboard</Link>
                {isStaff ? (
                  <>
                    <Link to="/discovery" className="hover:text-slate-900">Discovery</Link>
                    <Link to="/operations" className="hover:text-slate-900">Operations</Link>
                    <Link to="/analytics" className="hover:text-slate-900">Analytics</Link>
                  </>
                ) : (
                  <>
                    <Link to="/applications" className="hover:text-slate-900">Applications</Link>
                    <Link to="/recommendations" className="hover:text-slate-900">Matches</Link>
                  </>
                )}
                <Link to="/interviews" className="hover:text-slate-900">Interviews</Link>
                <Link to="/notifications" className="hover:text-slate-900">Notifications</Link>
                <button
                  type="button"
                  onClick={handleLogout}
                  className="inline-flex items-center gap-1 rounded-lg border border-slate-200 px-3 py-1.5 text-slate-700 hover:bg-slate-100"
                >
                  <LogOut className="h-4 w-4" aria-hidden="true" />
                  Sign out
                </button>
              </>
            ) : (
              <>
                <Link to="/login" className="hover:text-slate-900">Sign in</Link>
                <Link to="/register" className="rounded-lg bg-brand-600 px-3.5 py-1.5 text-white hover:bg-brand-700">
                  Get started
                </Link>
              </>
            )}
          </nav>
        </div>
      </header>
      <main id="main-content" className="mx-auto max-w-6xl px-4 py-8 sm:px-6">
        <Outlet />
      </main>
    </div>
  );
}
