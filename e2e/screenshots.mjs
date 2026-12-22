import { chromium } from '@playwright/test';
import fs from 'node:fs';

const base = process.env.E2E_BASE_URL || 'http://localhost:4300';
const out = '../docs/screenshots';
fs.mkdirSync(out, { recursive: true });

const browser = await chromium.launch();

async function newPage() {
  const context = await browser.newContext({ viewport: { width: 1440, height: 900 } });
  return { context, page: await context.newPage() };
}

async function login(page, email, password) {
  await page.goto(`${base}/login`);
  await page.getByTestId('login-email').fill(email);
  await page.getByTestId('login-password').fill(password);
  await page.getByTestId('login-submit').click();
}

{
  const { context, page } = await newPage();
  await page.goto(`${base}/login`);
  await page.waitForTimeout(800);
  await page.screenshot({ path: `${out}/login.png` });
  await login(page, 'admin@citycare-demo.example.com', 'Demo1234!');
  await page.waitForURL(/dashboard/);
  await page.waitForTimeout(1500);
  await page.screenshot({ path: `${out}/dashboard.png`, fullPage: true });
  await page.getByRole('link', { name: 'Patients' }).first().click();
  await page.waitForTimeout(1200);
  await page.screenshot({ path: `${out}/patients.png`, fullPage: true });
  await page.getByRole('link', { name: 'Pharmacy' }).first().click();
  await page.waitForTimeout(1200);
  await page.screenshot({ path: `${out}/pharmacy.png`, fullPage: true });
  await page.getByRole('link', { name: 'IPD & Beds' }).first().click();
  await page.waitForTimeout(1200);
  await page.screenshot({ path: `${out}/ipd-bed-board.png`, fullPage: true });
  await context.close();
}

{
  const { context, page } = await newPage();
  await login(page, 'patient.portal@citycare-demo.example.com', 'Demo1234!');
  await page.waitForURL(/portal/);
  await page.waitForTimeout(1200);
  await page.screenshot({ path: `${out}/patient-portal.png`, fullPage: true });
  await context.close();
}

{
  const { context, page } = await newPage();
  await login(page, 'platform@mediflow.example.com', 'Platform123!');
  await page.waitForURL(/super-admin/);
  await page.waitForTimeout(1200);
  await page.screenshot({ path: `${out}/super-admin.png`, fullPage: true });
  await context.close();
}

await browser.close();
console.log(`screenshots written to ${out}`);
