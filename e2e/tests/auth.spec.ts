import { expect, test } from '@playwright/test';

test.describe('authentication', () => {
  test('hospital administrator signs in and sees the dashboard', async ({ page }) => {
    await page.goto('/login');
    await page.getByTestId('login-email').fill('admin@citycare-demo.example.com');
    await page.getByTestId('login-password').fill('Demo1234!');
    await page.getByTestId('login-submit').click();

    await expect(page).toHaveURL(/\/dashboard/);
    await expect(page.getByRole('heading', { name: 'Dashboard' })).toBeVisible();
    await expect(page.getByText('CityCare Demo Hospital').first()).toBeVisible();
  });

  test('wrong password shows a safe error', async ({ page }) => {
    await page.goto('/login');
    await page.getByTestId('login-email').fill('admin@citycare-demo.example.com');
    await page.getByTestId('login-password').fill('not-the-password');
    await page.getByTestId('login-submit').click();
    await expect(page.getByText('Invalid email or password')).toBeVisible();
  });

  test('platform administrator reaches the super admin console', async ({ page }) => {
    await page.goto('/login');
    await page.getByTestId('login-email').fill('platform@mediflow.example.com');
    await page.getByTestId('login-password').fill('Platform123!');
    await page.getByTestId('login-submit').click();

    await expect(page).toHaveURL(/\/super-admin/);
    await expect(page.getByText('MediFlow Platform')).toBeVisible();
    await expect(page.getByText('Organizations').first()).toBeVisible();
  });
});
