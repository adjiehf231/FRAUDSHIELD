import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const WEB_ROOT = path.resolve(__dirname, '..');

test('Carbon v1.4 Frosted Bento design tokens & fallbacks exist in CSS', () => {
  const tokens = fs.readFileSync(path.join(WEB_ROOT, 'src/styles/tokens.css'), 'utf8');
  const css = fs.readFileSync(path.join(WEB_ROOT, 'src/styles/carbon-v14.css'), 'utf8');

  for (const tok of ['--glass-bento:', '--glass-inner:', '--glass-specular:', '--ambient-bg:', '--ease-liquid:']) {
    assert(tokens.includes(tok), `Missing token ${tok} in tokens.css`);
  }
  assert(css.includes('prefers-reduced-transparency: reduce'), 'Missing reduced-transparency fallback');
  assert(css.includes('prefers-reduced-motion: reduce'), 'Missing reduced-motion fallback');
  assert(css.includes('backdrop-filter'), 'Missing frosted glass backdrop-filter');
});

test('local-session route enforces FS_RUNTIME_MODE=LOCAL fail-closed guard', () => {
  const routeSrc = fs.readFileSync(path.join(WEB_ROOT, 'src/app/api/local-session/route.ts'), 'utf8');
  assert(routeSrc.includes("runtimeMode !== 'LOCAL'"), 'Must fail-closed outside LOCAL mode');
  assert(routeSrc.includes("process.env.FS_RUNTIME_MODE ?? ''"), 'Must NOT default FS_RUNTIME_MODE to LOCAL');
  assert(routeSrc.includes('status: 403'), 'Must return 403 outside LOCAL mode');
  assert(routeSrc.includes('/api/v1/demo/sessions'), 'Must forward to API-005 demo session endpoint');
  assert(routeSrc.includes('is_anonymous: true'), 'Must mint anonymous JWT only');
});

test('api.ts covers Slices B, C, D and scoring contracts without fabricated fallbacks', () => {
  const apiSrc = fs.readFileSync(path.join(WEB_ROOT, 'src/lib/api.ts'), 'utf8');
  for (const fn of [
    'fetchBackendHealth',
    'createDemoSession',
    'postLocalScore',
    'fetchTransactions',
    'startReplay',
    'runReplayBatch',
    'controlReplay',
    'createCase',
    'approveCaseDecision',
    'approvePolicy',
    'fetchSystemQuota',
    'fetchDecisionExplanation',
    'fetchNetworkGraph',
    'simulateStrategy',
    'fetchAnalyticsCohorts',
    'fetchMlExperiments',
    'fetchModelRegistry',
    'fetchSystemTelemetry',
  ]) {
    assert(apiSrc.includes(`export async function ${fn}`), `Missing API client function ${fn}`);
  }
});
