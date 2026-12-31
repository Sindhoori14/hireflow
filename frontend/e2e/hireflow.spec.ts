import { test, expect } from '@playwright/test';

test.describe('HireFlow core user journeys', () => {
  test('landing page navigates to open jobs', async ({ page }) => {
    await page.goto('/');
    await expect(page.getByText('HireFlow')).toBeVisible();
    await page.getByRole('link', { name: /browse open roles/i }).click();
    await expect(page.getByRole('heading', { name: /open positions/i })).toBeVisible();
  });

  test('login page renders accessible form controls', async ({ page }) => {
    await page.goto('/login');
    await expect(page.getByLabel(/email/i)).toBeVisible();
    await expect(page.getByLabel(/password/i)).toBeVisible();
    await expect(page.getByRole('button', { name: /sign in/i })).toBeVisible();
  });

  test('registration page renders role selector and required fields', async ({ page }) => {
    await page.goto('/register');
    await expect(page.getByLabel(/full name/i)).toBeVisible();
    await expect(page.getByLabel(/account type/i)).toBeVisible();
    await expect(page.getByRole('button', { name: /create account/i })).toBeVisible();
  });

  test('recruiter analytics and pipeline routes block unauthenticated visitors', async ({ page }) => {
    await page.goto('/analytics');
    await expect(page.getByRole('alert')).toContainText(/recruiter, hiring manager, or admin access/i);

    await page.goto('/jobs/demo-job/pipeline');
    await expect(page.getByRole('alert')).toContainText(/recruiter, hiring manager, or admin access/i);
  });
});
