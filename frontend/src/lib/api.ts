const API_BASE = import.meta.env.VITE_API_BASE_URL ?? 'http://localhost:8000/api/v1';

export interface AuthUser {
  id: string;
  email: string;
  full_name: string;
  role: 'admin' | 'recruiter' | 'hiring_manager' | 'candidate';
}

export interface JobItem {
  id: string;
  title: string;
  description: string;
  requirements?: string;
  category: string;
  employment_type: string;
  experience_level: string;
  location: string;
  is_remote: boolean;
  salary_min: number | null;
  salary_max: number | null;
  currency: string;
  min_years_experience?: number;
  status: string;
}

export interface ApplicationItem {
  id: string;
  job_id: string;
  status: string;
  cover_letter: string | null;
  rejection_reason: string | null;
  created_at: string;
}

export interface ApplicationHistoryItem {
  id: string;
  from_status: string | null;
  to_status: string;
  reason: string | null;
  created_at: string;
}

export class ApiError extends Error {
  status: number;
  code: string;

  constructor(message: string, status: number, code = 'request_error') {
    super(message);
    this.name = 'ApiError';
    this.status = status;
    this.code = code;
  }
}

export const AUTH_EXPIRED_EVENT = 'hireflow:auth-expired';

export function getToken(): string | null {
  return localStorage.getItem('hireflow_access_token');
}

export function clearAuthTokens(): void {
  localStorage.removeItem('hireflow_access_token');
  localStorage.removeItem('hireflow_refresh_token');
}

const UNSAFE_METHODS = new Set(['POST', 'PUT', 'PATCH', 'DELETE']);

function readCookie(name: string): string | null {
  const escaped = name.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
  const match = document.cookie.match(new RegExp(`(?:^|; )${escaped}=([^;]*)`));
  return match ? decodeURIComponent(match[1]) : null;
}

export async function apiFetch<T>(path: string, init: RequestInit = {}): Promise<T> {
  const token = getToken();
  const method = (init.method ?? 'GET').toUpperCase();
  const headers = new Headers(init.headers ?? {});
  if (!headers.has('Content-Type') && !(init.body instanceof FormData)) {
    headers.set('Content-Type', 'application/json');
  }
  if (token) {
    headers.set('Authorization', `Bearer ${token}`);
  }
  if (UNSAFE_METHODS.has(method) && !headers.has('X-CSRF-Token')) {
    const csrf = readCookie('hireflow_csrf');
    if (csrf) {
      headers.set('X-CSRF-Token', csrf);
    }
  }
  const res = await fetch(`${API_BASE}${path}`, {
    ...init,
    headers,
    credentials: 'include',
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    const code = err?.error?.code ?? 'request_error';
    const message = err?.error?.message ?? `Request failed (${res.status})`;
    if (res.status === 401 && token && !path.startsWith('/auth/login')) {
      clearAuthTokens();
      window.dispatchEvent(new CustomEvent(AUTH_EXPIRED_EVENT));
    }
    throw new ApiError(message, res.status, code);
  }
  if (res.status === 204) return undefined as T;
  return res.json() as Promise<T>;
}
