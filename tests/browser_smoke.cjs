const fs = require('node:fs');
const path = require('node:path');
const { chromium } = require('../frontend/node_modules/@playwright/test');

const root = path.resolve(__dirname, '..');
const report = JSON.parse(fs.readFileSync(path.join(root, 'docs', 'LOCAL_TEST_RESULTS.json'), 'utf8'));
const base = 'http://127.0.0.1:3100';
const edge = process.env.GREENSL_BROWSER_EXECUTABLE || 'C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe';

(async () => {
  const browser = await chromium.launch({ executablePath: edge, headless: true });
  const page = await browser.newPage({ viewport: { width: 1440, height: 1000 } });
  const failures = [];
  const pageErrors = [];
  page.on('pageerror', error => pageErrors.push(error.message));
  const routes = ['/', '/green-assessment', '/green-assessment/projects', '/green-assessment/projects/create', '/green-assessment/criteria', '/green-assessment/dataset',
    ...['', '/documents', '/analysis', '/assessment', '/score', '/recommendations'].map(suffix => `/green-assessment/projects/${report.project_id}${suffix}`)];
  const results = [];
  for (const width of [1440, 390]) {
    await page.setViewportSize({ width, height: 1000 });
    for (const route of routes) {
      const response = await page.goto(base + route, { waitUntil: 'networkidle' });
      const state = await page.evaluate(() => ({
        overflow: document.documentElement.scrollWidth > window.innerWidth + 1,
        heading: document.querySelector('h1')?.innerText,
        links: [...document.querySelectorAll('a[href]')].map(a => a.getAttribute('href')),
      }));
      results.push({ width, route, status: response.status(), overflow: state.overflow, heading: state.heading });
      if (response.status() !== 200 || state.overflow || !state.heading) failures.push({ width, route, ...state });
      if (state.links.some(link => /\/(materials|fire-safety|plan-analyzer|workspace)(\/|$)/.test(link))) failures.push({ route, reason: 'Unrelated module link' });
      if (route.endsWith('/analysis')) await page.screenshot({ path: path.join(root, '.runtime', `analysis-${width}.png`), fullPage: true });
    }
  }
  await page.setViewportSize({ width: 1440, height: 1000 });
  await page.goto(base + '/green-assessment/projects/create');
  const projectName = 'BROWSER TEST ONLY - removable';
  await page.locator('input[name="project_name"]').fill(projectName);
  const createdPromise = page.waitForResponse(r => r.url().endsWith('/projects') && r.request().method() === 'POST');
  await page.getByRole('button', { name: 'Create Project', exact: true }).click();
  const createdResponse = await createdPromise;
  const created = await createdResponse.json();
  if (createdResponse.status() !== 200) throw new Error('Browser project creation failed');
  await page.goto(base + `/green-assessment/projects/${created.id}/analysis`);
  const preparePromise = page.waitForResponse(r => r.url().endsWith('/prepare-uda-analysis'));
  await page.getByRole('button', { name: /Refresh UDA Analysis/ }).click();
  const emptyResponse = await preparePromise;
  if (emptyResponse.status() !== 400) throw new Error('Unexpected empty-project response');
  await page.getByText('Please upload at least one project document before running UDA analysis.').waitFor();
  await page.getByRole('link', { name: 'Go to Documents' }).waitFor();
  await page.goto(base + `/green-assessment/projects/${created.id}/documents`);
  await page.locator('select').first().selectOption({ label: 'Energy Reports' });
  await page.locator('input[type="file"]').setInputFiles(path.join(root, 'samples', 'DEMO_Energy.pdf'));
  const uploadPromise = page.waitForResponse(r => r.url().endsWith('/documents') && r.request().method() === 'POST');
  await page.getByRole('button', { name: 'Upload Document', exact: true }).click();
  if ((await uploadPromise).status() !== 200) throw new Error('Browser upload failed');
  await page.getByRole('button', { name: 'View UDA Document Analysis', exact: true }).click();
  await page.waitForURL(`**/projects/${created.id}/analysis`, { timeout: 120000 });
  await page.getByRole('heading', { name: /UDA Evidence Scoring/i }).waitFor();
  await page.goto(base + '/green-assessment/projects');
  const card = page.locator('article.project-card').filter({ hasText: projectName });
  await card.getByRole('button', { name: 'Delete Project' }).click();
  const deletedPromise = page.waitForResponse(r => r.url().endsWith(`/projects/${created.id}`) && r.request().method() === 'DELETE');
  await page.getByRole('dialog').getByRole('button', { name: 'Delete Project', exact: true }).click();
  if ((await deletedPromise).status() !== 200) throw new Error('Browser project deletion failed');
  await browser.close();
  const output = { routes: results, pageErrors, failures, browser_project_create_delete: true, empty_project_message: true, browser_upload_automatic_analysis_scoring: true };
  fs.writeFileSync(path.join(root, '.runtime', 'browser-results.json'), JSON.stringify(output, null, 2));
  console.log(JSON.stringify({ routesChecked: results.length, pageErrors, failures, browser_project_create_delete: true, empty_project_message: true }, null, 2));
  if (failures.length || pageErrors.length) process.exitCode = 1;
})().catch(error => { console.error(error); process.exitCode = 1; });
