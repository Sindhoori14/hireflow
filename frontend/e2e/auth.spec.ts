import { test, expect } from '@playwright/test';
import { uniqueEmail } from './fixtures';

test.describe('Authentication & RBAC flows', () => {
  test('candidate can register, sign in, persist session, and sign out', async ({ page }) => {
    const fullName = 'Jordan Candidate';
    const email = uniqueEmail('candidate-auth');
    const password = 'E2EPassword!234';

    await page.goto('/register');
    await page.getByLabel(/full name/i).fill(fullName);
    await page.getByLabel(/email/i).fill(email);
    await page.getByLabel(/password/i).fill(password);
    await page.getByLabel(/account type/i).selectOption('candidate');
    await page.getByRole('button', { name: /create account/i }).click();

    await expect(page).toHaveURL(/\/login$/);

    await page.getByLabel(/email/i).fill(email);
    await page.getByLabel(/password/i).fill(password);
    await page.getByRole('button', { name: /sign in/i }).click();

    await expect(page).toHaveURL(/\/dashboard$/);
    await expect(page.getByRole('heading', { name: new RegExp(`Welcome, ${fullName}`) })).toBeVisible();
    await expect(page.getByRole('link', { name: 'Applications', exact: true })).toBeVisible();
    await expect(page.getByRole('link', { name: 'Matches', exact: true })).toBeVisible();

    // Session persists across reload
    await page.reload();
    await expect(page.getByRole('heading', { name: new RegExp(`Welcome, ${fullName}`) })).toBeVisible();

    // Candidate cannot access staff-only routes
    await page.goto('/analytics');
    await expect(page.getByRole('alert')).toContainText(/recruiter, hiring manager, or admin access/i);

    await page.goto('/jobs/demo-job/pipeline');
    await expect(page.getByRole('alert')).toContainText(/recruiter, hiring manager, or admin access/i);

    // Sign out clears session
    await page.getByRole('button', { name: /sign out/i }).click();
    await expect(page).toHaveURL(/\/$/);
    await expect(page.getByRole('link', { name: 'Sign in' })).toBeVisible();

    // Protected dashboard asks unauthenticated visitors to sign in
    await page.goto('/dashboard');
    await expect(page.getByText(/please sign in to view your dashboard/i)).toBeVisible();
  });

  test('invalid credentials display an error alert on login page', async ({ page }) => {
    await page.goto('/login');
    await page.getByLabel(/email/i).fill(uniqueEmail('nonexistent'));
    await page.getByLabel(/password/i).fill('WrongPassword!99');
    await page.getByRole('button', { name: /sign in/i }).click();

    await expect(page.getByRole('alert')).toBeVisible();
    await expect(page).toHaveURL(/\/login$/);
  });
});
