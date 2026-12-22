import { expect, test } from '@playwright/test';

test('patient portal shows only the patient experience', async ({ page }) => {
  await page.goto('/login');
  await page.getByTestId('login-email').fill('patient.portal@citycare-demo.example.com');
  await page.getByTestId('login-password').fill('Demo1234!');
  await page.getByTestId('login-submit').click();

  await expect(page).toHaveURL(/\/portal/);
  await expect(page.getByText('Patient portal').first()).toBeVisible();
  await page.getByRole('link', { name: 'My Records' }).click();
  await expect(page.getByRole('heading', { name: 'My records' })).toBeVisible();
});

test('cross-tenant API access is denied', async ({ request }) => {
  const stamp = Date.now();
  const register = async (slug: string) => {
    const response = await request.post('/api/v1/auth/register-organization', {
      data: {
        organization_name: `E2E ${slug}`,
        slug,
        organization_type: 'clinic',
        organization_email: `contact@${slug}.example.com`,
        admin_full_name: 'E2E Admin',
        admin_email: `admin@${slug}.example.com`,
        admin_password: 'Passw0rd123',
      },
    });
    expect(response.status()).toBe(201);
    return response.json();
  };
  const tenantA = await register(`e2e-a-${stamp}`);
  const tenantB = await register(`e2e-b-${stamp}`);
  const patient = await request.post('/api/v1/patients', {
    headers: { Authorization: `Bearer ${tenantB.access_token}` },
    data: { first_name: 'Hidden', last_name: 'Patient' },
  });
  expect(patient.status()).toBe(201);
  const patientId = (await patient.json()).id;

  const crossRead = await request.get(`/api/v1/patients/${patientId}`, {
    headers: { Authorization: `Bearer ${tenantA.access_token}` },
  });
  expect(crossRead.status()).toBe(404);
});
