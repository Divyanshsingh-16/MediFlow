import { expect, test } from '@playwright/test';

test('reception books the next available doctor slot', async ({ page }) => {
  await page.goto('/login');
  await page.getByTestId('login-email').fill('admin@citycare-demo.example.com');
  await page.getByTestId('login-password').fill('Demo1234!');
  await page.getByTestId('login-submit').click();
  await expect(page).toHaveURL(/\/dashboard/);

  await page.getByRole('link', { name: 'Appointments' }).first().click();
  await page.getByRole('button', { name: 'Book appointment' }).click();

  const form = page.locator('form').filter({ has: page.locator('[formcontrolname="patient_id"]') }).first();
  await form.locator('select[formcontrolname="patient_id"]').selectOption({ index: 1 });
  await form.locator('select[formcontrolname="doctor_id"]').selectOption({ index: 1 });
  const tomorrow = new Date(Date.now() + 86400000).toISOString().slice(0, 10);
  await form.locator('input[formcontrolname="appointment_date"]').fill(tomorrow);

  await expect(page.getByTestId('slot-option').first()).toBeVisible({ timeout: 15000 });
  await page.locator('[data-testid="slot-option"]:not([disabled])').first().click();
  await page.getByTestId('confirm-booking').click();
  await expect(page.getByText(/Appointment .* booked/)).toBeVisible();
});
