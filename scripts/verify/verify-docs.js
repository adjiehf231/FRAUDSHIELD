#!/usr/bin/env node
'use strict';
const crypto = require('node:crypto');
const fs = require('node:fs');
const path = require('node:path');
const { loadProjectContext } = require('../../ai-orchestrator/scripts/lib/project-context');
const { checkMemory } = require('../../ai-orchestrator/scripts/lib/memory');
const { syncManualAgentRules } = require('./sync-antigravity-rules');

const root = path.resolve(__dirname, '../..');
const expectedR03Sha = '1336cc4c19cbd3600b629aa5d0bab40dc0ae4f6456f56c663d93148279e67d45';

function assert(cond, msg) {
  if (!cond) throw new Error(msg);
}

const r03Path = path.join(root, 'docs/architecture/MASTER_BLUEPRINT_FRAUDSHIELD_v1.0_R03.md');
assert(fs.existsSync(r03Path), 'Missing R03 Master Blueprint');
const actualR03Sha = crypto.createHash('sha256').update(fs.readFileSync(r03Path)).digest('hex');
assert(actualR03Sha === expectedR03Sha, `R03 Blueprint SHA-256 drifted: ${actualR03Sha}`);

for (const rel of [
  'docs/qa/G0b_EXECUTION_MASTER_PLAN_FRAUDSHIELD_v1.0.md',
  'docs/qa/G0b_TECHNICAL_FEASIBILITY_PLAN_FRAUDSHIELD_v1.0.md',
  'docs/adr/ADR-019-S2-CLOSURE-AND-D01-RECONCILIATION.md',
  'docs/design/UI_UX_MASTER_SPECIFICATION_FRAUDSHIELD_v1.0.md',
  'AGENTS.md',
  '.agents/skills/implement-feature/SKILL.md',
  'ai-orchestrator/PROJECT_CONTEXT.md'
]) {
  assert(fs.existsSync(path.join(root, rel)), `Missing required project file: ${rel}`);
}

const g0b = fs.readFileSync(path.join(root, 'docs/qa/G0b_EXECUTION_MASTER_PLAN_FRAUDSHIELD_v1.0.md'), 'utf8');
assert(g0b.includes('RECONCILED (`ADR-019`'), 'G0b D01 reconciliation record missing');

const ctx = loadProjectContext(path.join(root, 'ai-orchestrator'));
assert(ctx.PROJECT_NAME === 'FRAUDSHIELD' && ctx.PROJECT_ID === 'FS', `Unexpected orchestrator context: ${JSON.stringify(ctx)}`);

const memoryCount = checkMemory(root);
assert(memoryCount >= 1, 'Expected indexed FRAUDSHIELD memory entries');

const manualRuleCount = syncManualAgentRules({ check: true });
assert(manualRuleCount >= 33, 'Expected 33 Antigravity manual agent rules in .agents/rules/');

console.log(`FRAUDSHIELD document & memory integrity verified (R03 SHA=${actualR03Sha.slice(0, 12)}, memory=${memoryCount}, manualRules=${manualRuleCount}).`);
