#!/usr/bin/env node
'use strict';
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

const root = path.resolve(__dirname, '../..');
const protoDir = path.join(root, 'docs/design/prototypes');
const files = [
  ['FRAUDSHIELD_v1.0_P_ATLAS_INTELLIGENCE_WORKSPACE.html', 'atlas'],
  ['FRAUDSHIELD_v1.0_P_CARBON_RISK_TERMINAL.html', 'carbon'],
  ['FRAUDSHIELD_v1.0_P_PORCELAIN_ANALYTICS_STUDIO.html', 'porcelain']
];

function assert(cond, msg) {
  if (!cond) throw new Error(msg);
}

function lum(hex) {
  let h = hex.replace('#', '');
  if (h.length === 3) h = h.split('').map(c => c + c).join('');
  const [r, g, b] = [0, 2, 4].map(i => {
    const c = parseInt(h.slice(i, i + 2), 16) / 255;
    return c <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4;
  });
  return 0.2126 * r + 0.7152 * g + 0.0722 * b;
}

function cr(a, b) {
  const l1 = lum(a), l2 = lum(b);
  return (Math.max(l1, l2) + 0.05) / (Math.min(l1, l2) + 0.05);
}

function parseVars(block) {
  const vars = {};
  for (const m of block.matchAll(/--([a-z-]+):\s*(#[0-9a-fA-F]{3,8})/g)) {
    vars[m[1]] = m[2];
  }
  return vars;
}

function runSmokeVm(script, name, concept) {
  const appNode = { innerHTML: '', inert: false, contains: () => false };
  const overlayNode = { hidden: true, innerHTML: '', className: '', querySelector: () => null };
  const toastNode = { hidden: true, textContent: '' };
  const sandbox = {
    console,
    Math,
    Number,
    String,
    Array,
    Object,
    JSON,
    Intl,
    URL: { createObjectURL: () => 'blob:mock', revokeObjectURL: () => {} },
    Blob: function Blob() {},
    CSS: { escape: s => String(s) },
    navigator: {},
    setTimeout: () => 1,
    clearTimeout: () => {},
    window: { scrollTo: () => {}, isSecureContext: false },
    document: {
      documentElement: { lang: 'en', dataset: {} },
      body: { className: '', style: {} },
      title: '',
      activeElement: null,
      getElementById: id => (id === 'app' ? appNode : id === 'overlay' ? overlayNode : id === 'toast' ? toastNode : null),
      addEventListener: () => {},
      querySelector: () => null,
      querySelectorAll: () => []
    }
  };
  sandbox.globalThis = sandbox;
  const ctx = vm.createContext(sandbox);
  vm.runInContext(script + '\n;globalThis.__verify={S,D,pages,renderers,render,login,csvCell,action};', ctx, { filename: name });
  const v = ctx.__verify;
  assert(v.pages.length === 18, `${name}: expected 18 pages, got ${v.pages.length}`);
  assert(v.csvCell('=SUM(A1:A2)') === `"'=SUM(A1:A2)"`, `${name}: csvCell formula neutralization failed`);
  assert(v.csvCell('+123') === `"'+123"`, `${name}: csvCell plus neutralization failed`);

  for (const lang of ['en', 'id']) {
    v.S.lang = lang;
    for (const role of ['D', 'F', 'R', 'E', 'A', 'V']) {
      v.S.role = role;
      for (const vs of ['normal', 'loading', 'error', 'stale']) {
        v.S.viewState = vs;
        for (const p of v.pages) {
          if (p[0] === 'login') {
            v.S.auth = false;
            v.S.page = 'login';
          } else {
            v.S.auth = true;
            v.S.page = p[0];
          }
          v.render(true);
          assert(appNode.innerHTML.length > 100, `${name} (${concept}): empty render on ${p[0]}/${lang}/${role}/${vs}`);
        }
      }
    }
  }
}

for (const [name, concept] of files) {
  const filePath = path.join(protoDir, name);
  assert(fs.existsSync(filePath), `Missing prototype: ${name}`);
  const html = fs.readFileSync(filePath, 'utf8');

  // 1. Offline / Anti-AI-Slop checks
  assert(!/https?:\/\//i.test(html), `${name}: external URL detected`);
  assert(!/[\u{1F300}-\u{1FAFF}]/u.test(html), `${name}: emoji character detected`);
  assert(html.includes('prefers-reduced-motion'), `${name}: missing prefers-reduced-motion`);
  assert(html.includes('class="skip"'), `${name}: missing skip link`);
  assert(html.includes(`CONCEPT='${concept}'`), `${name}: missing CONCEPT='${concept}'`);

  // 2. Contrast WCAG AA (>= 4.5:1)
  const darkBlock = html.match(/:root\{([^}]+)\}/)?.[1] || '';
  const lightBlock = html.match(/\[data-theme=light\]\{([^}]+)\}/)?.[1] || '';
  const dark = parseVars(darkBlock);
  const light = { ...dark, ...parseVars(lightBlock) };
  for (const [themeName, t] of [['dark', dark], ['light', light]]) {
    for (const fg of ['text', 'muted']) {
      for (const bg of ['bg', 'surface', 'raised', 'selected']) {
        const ratio = cr(t[fg], t[bg]);
        assert(ratio >= 4.5, `${name} (${themeName}): ${fg} (${t[fg]}) on ${bg} (${t[bg]}) = ${ratio.toFixed(2)} < 4.5`);
      }
    }
    for (const [fg, bg] of [['green', 'greenbg'], ['amber', 'amberbg'], ['red', 'redbg'], ['purple', 'purplebg'], ['link', 'surface'], ['link', 'selected']]) {
      const ratio = cr(t[fg], t[bg]);
      assert(ratio >= 4.5, `${name} (${themeName}): ${fg} (${t[fg]}) on ${bg} (${t[bg]}) = ${ratio.toFixed(2)} < 4.5`);
    }
  }

  // 3. Canonical R03 §15/§24 enums and zero stale enum drift
  const script = html.slice(html.indexOf('<script>') + 8, html.lastIndexOf('</script>'));
  for (const required of ['CREATED', 'ASSIGNED', 'INVESTIGATING', 'PENDING_APPROVAL', 'CONFIRMED_FRAUD', 'CONFIRMED_LEGITIMATE', 'INCONCLUSIVE', 'SUBMITTED']) {
    assert(script.includes(required), `${name}: missing canonical state/enum ${required}`);
  }
  for (const forbidden of ["'IN_PROGRESS'", "'PENDING_REVIEW'", "'FALSE_POSITIVE'", "'READY'"]) {
    assert(!script.includes(forbidden), `${name}: stale non-canonical enum ${forbidden} found`);
  }

  // 4. Security & UX invariants + full 18-screen × 6-role × 4-state × 2-locale VM render execution
  assert(script.includes('csvCell'), `${name}: missing formula-safe CSV escaping`);
  assert(script.includes('captureFocus') && script.includes('restoreFocus'), `${name}: missing focus preservation helper`);
  assert(script.includes('viewState') && script.includes('rolePerm'), `${name}: missing 6-state / role preview support`);
  runSmokeVm(script, name, concept);
}

console.log(`All ${files.length} FRAUDSHIELD HTML prototypes passed WCAG AA contrast, enum parity, CSV safety, and 18x6x4x2 render matrix.`);
