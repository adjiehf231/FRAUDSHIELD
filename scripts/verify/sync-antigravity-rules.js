#!/usr/bin/env node
'use strict';

const fs = require('node:fs');
const path = require('node:path');
const { buildArtifacts } = require('../../ai-orchestrator/scripts/sync-adapters');
const { formatFrontmatter, parseFrontmatter } = require('../../ai-orchestrator/scripts/lib/frontmatter');

const MAX_RULE_BYTES = 24000;
const ROOT_DIR = path.resolve(__dirname, '../..');
const ORCHESTRATOR_DIR = path.join(ROOT_DIR, 'ai-orchestrator');
const RULES_DIR = path.join(ROOT_DIR, '.agents', 'rules');
const AGENT_PROFILE_RE = /^\.opencode\/agents\/([a-z0-9-]+)\.md$/;

/**
 * Render all FRAUDSHIELD-bound agent profiles as Antigravity `trigger: manual` rules
 * so each role appears under `@` -> Rules (`@rules:<name>`) without consuming auto budget.
 */
function buildManualAgentRules() {
  const { files } = buildArtifacts(ORCHESTRATOR_DIR, { referencePrefix: 'ai-orchestrator' });
  const rules = new Map();

  for (const [relativePath, content] of [...files.entries()].sort(([a], [b]) => a.localeCompare(b, 'en'))) {
    const match = AGENT_PROFILE_RE.exec(relativePath);
    if (!match) continue;

    const id = match[1];
    const { attributes, body } = parseFrontmatter(content, relativePath);
    const description = String(attributes.description || '').trim();
    if (!description) {
      throw new Error(`${relativePath}: expected nonempty description`);
    }

    const rendered = formatFrontmatter({ trigger: 'manual', description }, body.trim());
    const byteLength = Buffer.byteLength(rendered, 'utf8');
    if (byteLength > MAX_RULE_BYTES) {
      throw new Error(`.agents/rules/${id}.md exceeds Antigravity 24,000-byte cap (${byteLength} bytes)`);
    }
    if (/\$\{[A-Z0-9_]+\}/.test(rendered)) {
      throw new Error(`.agents/rules/${id}.md contains unexpanded context placeholders`);
    }

    // Re-parse formatted output to guarantee valid Antigravity frontmatter before writing.
    const verified = parseFrontmatter(rendered, `.agents/rules/${id}.md`);
    if (verified.attributes.trigger !== 'manual') {
      throw new Error(`.agents/rules/${id}.md: trigger must be 'manual'`);
    }

    rules.set(`${id}.md`, rendered);
  }

  if (rules.size === 0) {
    throw new Error('No agent profiles found when generating .agents/rules');
  }

  return rules;
}

/**
 * Synchronize or verify `.agents/rules/*.md` against canonical `ai-orchestrator/agents/`.
 * @param {{ check?: boolean }} [options]
 * @returns {number} Count of verified/synced manual rules
 */
function syncManualAgentRules({ check = false } = {}) {
  const expected = buildManualAgentRules();
  const existingEntries = fs.existsSync(RULES_DIR)
    ? fs.readdirSync(RULES_DIR, { withFileTypes: true }).filter(e => e.isFile() && e.name.endsWith('.md')).map(e => e.name)
    : [];

  if (check) {
    const drift = [];
    for (const [filename, content] of expected) {
      const target = path.join(RULES_DIR, filename);
      if (!fs.existsSync(target) || !fs.readFileSync(target).equals(Buffer.from(content, 'utf8'))) {
        drift.push(filename);
      }
    }
    for (const filename of existingEntries) {
      if (!expected.has(filename)) drift.push(`${filename} (stale)`);
    }
    if (drift.length > 0) {
      throw new Error(`Antigravity manual rules out of sync. Run node scripts/verify/sync-antigravity-rules.js:\n${drift.join('\n')}`);
    }
    return expected.size;
  }

  fs.mkdirSync(RULES_DIR, { recursive: true });
  for (const filename of existingEntries) {
    if (!expected.has(filename)) {
      fs.unlinkSync(path.join(RULES_DIR, filename));
    }
  }
  for (const [filename, content] of expected) {
    fs.writeFileSync(path.join(RULES_DIR, filename), content, 'utf8');
  }
  return expected.size;
}

if (require.main === module) {
  const check = process.argv.includes('--check');
  const count = syncManualAgentRules({ check });
  console.log(`${check ? 'Verified' : 'Synced'} ${count} Antigravity manual agent rules in .agents/rules/.`);
}

module.exports = { buildManualAgentRules, syncManualAgentRules };
