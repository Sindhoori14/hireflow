import { test, expect } from '@playwright/test';
import {
  createAndPublishJob,
  injectSession,
  registerAndLoginViaApi,
  uniqueEmail,
} from './fixtures';

test.describe('End-to-end candidate & recruiter workflows', () => {
  test('recruiter publishes a job, candidate applies, and recruiter views pipeline & analytics', async ({
    page,
    request,
  }) => {
    const uniqueTitle = `Staff Platform Engineer ${Date.now()}`;
    const recruiterSession = await registerAndLoginViaApi(request, {
      fullName: 'Taylor Recruiter',
      email: uniqueEmail('recruiter-wf'),
      password: 'RecruiterPassword!234',
      role: 'recruiter',
    });
    const candidateSession = await registerAndLoginViaApi(request, {
      fullName: 'Alex Applicant',
      email: uniqueEmail('candidate-wf'),
      password: 'CandidatePassword!234',
      role: 'candidate',
    });

    const job = await createAndPublishJob(request, recruiterSession.accessToken, uniqueTitle);

    // 1. Candidate searches open jobs, views details, and submits an application
    await injectSession(page, candidateSession);
    await page.goto('/jobs');
    await page.getByLabel(/search jobs/i).fill(uniqueTitle);
    await expect(page.getByRole('link', { name: uniqueTitle })).toBeVisible();
    await page.getByRole('link', { name: uniqueTitle }).click();

    await expect(page.getByRole('heading', { name: uniqueTitle })).toBeVisible();
    await page.getByRole('button', { name: /submit application/i }).click();
    await expect(page.getByText(/application submitted successfully/i)).toBeVisible();

    await page.goto('/applications');
    await expect(page.getByRole('heading', { name: /my applications/i })).toBeVisible();
    await expect(page.getByText(/applied/i).first()).toBeVisible();

    // 2. Recruiter verifies dashboard, analytics, operations, and Kanban pipeline board
    await injectSession(page, recruiterSession);
    await page.goto('/dashboard');
    await expect(page.getByRole('heading', { name: /Welcome, Taylor Recruiter/ })).toBeVisible();
    await expect(page.getByRole('link', { name: /open analytics dashboard/i })).toBeVisible();

    await page.goto('/analytics');
    await expect(page.getByRole('heading', { name: /analytics/i }).first()).toBeVisible();

    await page.goto('/operations');
    await expect(page.getByRole('heading', { name: /operations/i }).first()).toBeVisible();

    await page.goto(`/jobs/${job.id}/pipeline`);
    await expect(page.getByRole('heading', { name: new RegExp(uniqueTitle) })).toBeVisible();
    await expect(page.getByText(/applied/i).first()).toBeVisible();
  });
});
