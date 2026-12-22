import { expect, test } from '@playwright/test';

async function loginAsAdmin(page: import('@playwright/test').Page) {
  await page.goto('/login');
  await page.getByTestId('login-email').fill('admin@citycare-demo.example.com');
  await page.getByTestId('login-password').fill('Demo1234!');
  await page.getByTestId('login-submit').click();
  await expect(page).toHaveURL(/\/dashboard/);
}

test('reception registers a patient and finds them in the registry', async ({ page }) => {
  await loginAsAdmin(page);
  await page.getByRole('link', { name: 'Patients' }).first().click();
  await expect(page.getByRole('heading', { name: 'Patients' })).toBeVisible();

  const unique = `E2E${Date.now().toString().slice(-6)}`;
  await page.getByRole('button', { name: 'Register patient' }).click();
  const form = page.locator('form').filter({ has: page.locator('input[formcontrolname="first_name"]') });
  await form.locator('input[formcontrolname="first_name"]').fill(`Test${unique}`);
  await form.locator('input[formcontrolname="last_name"]').fill('Patient');
  await form.locator('input[formcontrolname="phone"]').fill('+919876500000');
  await form.getByRole('button', { name: 'Register patient' }).click();

  await expect(page.getByText(`Test${unique} Patient`).first()).toBeVisible();

  await page.getByPlaceholder('Search by name, phone or patient number').fill(`Test${unique}`);
  await page.getByRole('button', { name: 'Search' }).click();
  await expect(page.getByText(`Test${unique} Patient`).first()).toBeVisible();
});
