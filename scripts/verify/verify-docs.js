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

const requiredFiles = [
  'README.md',
  'CHANGELOG.md',
  'docs/README.md',
  'docs/governance/PROJECT_GOVERNANCE_AND_ROADMAP.md',
  'docs/governance/DELIVERY_ROADMAP.md',
  'docs/governance/CHANGE_REQUEST_REGISTER.md',
  'docs/governance/RISK_REGISTER.md',
  'docs/adr/README.md',
  'docs/adr/ADR-019-S2-CLOSURE-AND-D01-RECONCILIATION.md',
  'docs/product/BRD_FRAUDSHIELD_v1.0.md',
  'docs/product/PRD_FRAUDSHIELD_v1.0.md',
  'docs/product/SRS/SRS_FRAUDSHIELD_v1.0.md',
  'docs/design/UI_UX_MASTER_SPECIFICATION_FRAUDSHIELD_v1.0.md',
  'docs/design/NFR/NFR_SPECIFICATION_v1.0.md',
  'docs/design/G1_REVIEW_RUBRIC_TEMPLATE.md',
  'docs/architecture/SYSTEM_ARCHITECTURE_OVERVIEW.md',
  'docs/architecture/SECURITY_AND_THREAT_MODEL.md',
  'docs/architecture/ML_AND_MLOPS_ARCHITECTURE.md',
  'docs/architecture/DATA_DICTIONARY_AND_ERD_OVERVIEW.md',
  'docs/api/README.md',
  'docs/api/API_CONTRACT_INDEX.md',
  'docs/memory/PROJECT_STATE.md',
  'docs/memory/SESSION_HANDOFF.md',
  'docs/qa/G0b_EXECUTION_MASTER_PLAN_FRAUDSHIELD_v1.0.md',
  'docs/qa/G0b_TECHNICAL_FEASIBILITY_PLAN_FRAUDSHIELD_v1.0.md',
  'docs/qa/MASTER_TEST_STRATEGY_AND_RTM.md',
  'docs/qa/DEFECT_LOG.md',
  'docs/reports/README.md',
  'docs/operations/README.md',
  'AGENTS.md',
  '.agents/skills/implement-feature/SKILL.md',
  'ai-orchestrator/PROJECT_CONTEXT.md'
];

for (const rel of requiredFiles) {
  assert(fs.existsSync(path.join(root, rel)), `Missing required project file: ${rel}`);
}

const linkCheckedDocs = requiredFiles.filter(
  rel => rel.endsWith('.md') && !rel.startsWith('ai-orchestrator/') && !rel.startsWith('.agents/') && rel !== 'AGENTS.md'
);
for (const rel of linkCheckedDocs) {
  const fullPath = path.join(root, rel);
  const markdown = fs.readFileSync(fullPath, 'utf8').replace(/```[\s\S]*?```/g, '');
  const baseDir = path.dirname(fullPath);
  for (const match of markdown.matchAll(/\[[^\]]+\]\(([^)]+)\)/g)) {
    const rawTarget = match[1].trim();
    if (!rawTarget || /^(?:https?:|mailto:|file:|#)/i.test(rawTarget)) continue;
    const cleanTarget = rawTarget.split('#')[0];
    const resolved = path.resolve(baseDir, cleanTarget || '.');
    assert(fs.existsSync(resolved), `Broken relative link in ${rel}: ${rawTarget}`);
  }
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
