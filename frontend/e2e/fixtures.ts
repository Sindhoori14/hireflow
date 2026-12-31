import type { APIRequestContext, Page } from '@playwright/test';

export const API_BASE = process.env.E2E_API_BASE_URL ?? 'http://127.0.0.1:8000/api/v1';

export function uniqueEmail(prefix: string): string {
  const stamp = `${Date.now()}-${Math.floor(Math.random() * 1_000_000)}`;
  return `${prefix}-${stamp}@hireflow-e2e.local`;
}

export interface AuthSession {
  accessToken: string;
  refreshToken: string;
  user: {
    id: string;
    email: string;
    full_name: string;
    role: 'admin' | 'recruiter' | 'hiring_manager' | 'candidate';
  };
}

export async function registerAndLoginViaApi(
  request: APIRequestContext,
  opts: { fullName: string; email: string; password: string; role: 'candidate' | 'recruiter' },
): Promise<AuthSession> {
  const regResp = await request.post(`${API_BASE}/auth/register`, {
    data: {
      full_name: opts.fullName,
      email: opts.email,
      password: opts.password,
      role: opts.role,
      organization_name: opts.role === 'recruiter' ? `${opts.fullName} Hiring Org` : undefined,
    },
  });
  if (!regResp.ok()) {
    throw new Error(`Register failed (${regResp.status()}): ${await regResp.text()}`);
  }

  const loginResp = await request.post(`${API_BASE}/auth/login`, {
    data: { email: opts.email, password: opts.password },
  });
  if (!loginResp.ok()) {
    throw new Error(`Login failed (${loginResp.status()}): ${await loginResp.text()}`);
  }

  const data = await loginResp.json();
  return {
    accessToken: data.access_token,
    refreshToken: data.refresh_token,
    user: data.user,
  };
}

export async function injectSession(page: Page, session: AuthSession): Promise<void> {
  await page.goto('/');
  await page.evaluate((s) => {
    localStorage.setItem('hireflow_access_token', s.accessToken);
    localStorage.setItem('hireflow_refresh_token', s.refreshToken);
    localStorage.setItem('hireflow_user', JSON.stringify(s.user));
  }, session);
}

export async function createAndPublishJob(
  request: APIRequestContext,
  accessToken: string,
  title: string,
): Promise<{ id: string; title: string }> {
  const createResp = await request.post(`${API_BASE}/jobs`, {
    headers: { Authorization: `Bearer ${accessToken}` },
    data: {
      title,
      description: 'Build and operate reliable distributed recruitment services using Python and TypeScript.',
      requirements: 'Strong experience with FastAPI, React, PostgreSQL, and automated testing.',
      category: 'Engineering',
      employment_type: 'full_time',
      experience_level: 'senior',
      min_years_experience: 4,
      location: 'Remote',
      is_remote: true,
      salary_min: 140000,
      salary_max: 180000,
      currency: 'USD',
      skills: [
        { name: 'Python', is_required: true, weight: 2.0 },
        { name: 'React', is_required: true, weight: 1.5 },
        { name: 'PostgreSQL', is_required: false, weight: 1.0 },
      ],
    },
  });
  if (!createResp.ok()) {
    throw new Error(`Job create failed (${createResp.status()}): ${await createResp.text()}`);
  }
  const job = await createResp.json();

  const publishResp = await request.post(`${API_BASE}/jobs/${job.id}/publish`, {
    headers: { Authorization: `Bearer ${accessToken}` },
  });
  if (!publishResp.ok()) {
    throw new Error(`Job publish failed (${publishResp.status()}): ${await publishResp.text()}`);
  }
  return { id: job.id, title: job.title };
}
