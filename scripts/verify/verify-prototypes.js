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
  vm.runInContext(script + '\n;globalThis.__verify={S,D,pages,renderers,render,login,csvCell,action,commandResults,rolePerm};', ctx, { filename: name });
  const v = ctx.__verify;
  assert(v.pages.length === 18, `${name}: expected 18 pages, got ${v.pages.length}`);
  assert(v.csvCell('=SUM(A1:A2)') === `"'=SUM(A1:A2)"`, `${name}: csvCell formula neutralization failed`);
  assert(v.csvCell('+123') === `"'+123"`, `${name}: csvCell plus neutralization failed`);

  // DEF-UX-001: Role gating, maker-checker separation, /access active role, filtered command palette
  v.S.auth = true; v.S.viewState = 'normal'; v.S.lang = 'en'; v.S.scope = 'A';
  v.S.role = 'V';
  const prevAck = v.D().ack.length;
  v.action('ack', 'TX-A-0104');
  assert(v.D().ack.length === prevAck, `${name}: DEF-UX-001 Auditor role mutated alerts ack`);
  const prevCases = v.D().cases.length;
  v.action('attachentity', 'CUS-A-041');
  assert(v.D().cases.length === prevCases, `${name}: DEF-UX-001 Auditor role mutated cases via attachentity`);
  v.action('policyvalidate', '');
  assert(v.D().policy.validated === false, `${name}: DEF-UX-001 Auditor role mutated policy validation`);
  v.S.role = 'F';
  assert(!v.commandResults('').includes('data-arg="policies"'), `${name}: DEF-UX-001 Command palette exposed unauthorized /policies to Analyst F`);
  v.S.page = 'access'; v.render(true);
  assert(appNode.innerHTML.includes('>F<') && !appNode.innerHTML.includes('D is a constrained access profile'), `${name}: DEF-UX-001 /access still hardcoded role D`);
  v.S.role = 'R';
  const c0 = v.D().cases[0];
  v.D().selectedCase = c0.id;
  c0.state = 'PENDING_APPROVAL'; c0.maker = 'R'; c0.proposal = 'INCONCLUSIVE';
  v.action('checker', 'approve');
  assert(c0.state === 'PENDING_APPROVAL', `${name}: DEF-UX-001 Role R allowed self-approval of own case`);
  c0.maker = 'F';
  v.action('checker', 'approve');
  assert(c0.state === 'CLOSED', `${name}: DEF-UX-001 Distinct Role R checker could not approve F case`);

  // DEF-UX-002: Inline validation attributes & error alerts
  v.S.role = 'D'; v.S.page = 'cases'; v.S.caseDraft = '   ';
  const cOpen = v.D().cases.find(c => c.state !== 'CLOSED') || v.D().cases[1];
  v.D().selectedCase = cOpen.id; cOpen.state = 'OPEN';
  v.action('appendnote', '');
  assert(Boolean(v.S.errors['case-note']), `${name}: DEF-UX-002 empty note did not populate S.errors['case-note']`);
  assert(appNode.innerHTML.includes('aria-invalid="true"') && appNode.innerHTML.includes('aria-describedby="case-note-err"') && appNode.innerHTML.includes('role="alert"'), `${name}: DEF-UX-002 missing inline ARIA error alert markup`);
  v.S.errors = {};

  // DEF-UX-003, DEF-UX-009, DEF-UX-010 checks
  v.S.page = 'overview'; v.S.navOpen = false; v.render(true);
  assert(!appNode.innerHTML.includes('aria-label="<span'), `${name}: malformed HTML inside aria-label`);
  assert(appNode.innerHTML.indexOf('<header class="topbar">') < appNode.innerHTML.indexOf('<aside id="mobile-drawer"'), `${name}: DEF-UX-003 topbar must precede sidebar in DOM order`);
  assert(appNode.innerHTML.includes('nav-backdrop'), `${name}: DEF-UX-003 missing mobile nav-backdrop`);
  if (concept === 'carbon') {
    assert(appNode.innerHTML.includes('Review desk'), `${name}: DEF-UX-010 Carbon overview omitted Review desk panel`);
  }
  v.S.navOpen = true; v.render(false);
  assert(appNode.innerHTML.includes('role="dialog" aria-modal="true"') && appNode.innerHTML.includes('sidebar-close'), `${name}: DEF-UX-003 mobile open drawer missing dialog modal attributes or close button`);
  v.S.navOpen = false;
  v.S.viewState = 'stale';
  v.action('ack', 'TX-A-0104');
  assert(!v.D().ack.includes('TX-A-0104'), `${name}: DEF-UX-010 Stale mode failed to block ack mutation`);
  v.S.viewState = 'normal';
  v.S.page = 'analytics'; v.render(true);
  assert(appNode.innerHTML.includes('0.0%') && appNode.innerHTML.includes('>N/A<'), `${name}: DEF-UX-010 Analytics default view must include both 0.0% true zero and N/A zero denominator`);
  v.S.page = 'about'; v.render(true);
  assert((appNode.innerHTML.match(/<h1[\s>]/g) || []).length === 1, `${name}: DEF-UX-009 /about must have exactly 1 <h1>`);
  v.S.auth = false; v.S.page = 'login'; v.render(true);
  assert(appNode.innerHTML.includes('<main id="main"') && (appNode.innerHTML.match(/<h1[\s>]/g) || []).length === 1, `${name}: DEF-UX-009 /login must have <main id="main"> and exactly 1 <h1>`);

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
  assert(!html.includes('.tablewrap button{min-height:36px}') && html.includes('button.inline{background:transparent;border:0;padding:3px 6px;min-height:26px;min-width:24px'), `${name}: DEF-UX-004 target size regression`);
  assert(html.includes('details summary{cursor:pointer;display:inline-flex;align-items:center;min-height:28px;min-width:24px'), `${name}: DEF-UX-004 <summary> AA target size missing`);
  assert(html.includes('body.atlas .navscroll{padding:9px 7px;overflow-y:auto;overflow-x:hidden') && html.includes('--flytop'), `${name}: DEF-UX-006 Atlas short-viewport sidebar scroll/flyout fix missing`);
  assert(html.includes('.navgroup:nth-last-child(-n+3) .navitems') && script.includes("addEventListener('focusin'"), `${name}: DEF-UX-007 Porcelain dropdown focusout/right-edge alignment missing`);
  assert(script.includes('strategy-split') && !script.includes('grid-template-columns: minmax(0,1fr) minmax(0,1.35fr)'), `${name}: DEF-UX-008 strategy inline grid lock present`);
  assert(script.includes("T('MODULE','MODUL')") && script.includes("T('Recall / probability','Recall / probabilitas')") && script.includes("T('16 modules / 18 screens','16 modul / 18 layar')") && script.includes("T('Public repository / Pages','Repositori publik / Pages')"), `${name}: DEF-UX-011 Indonesian localization gap`);
  assert(script.includes('#overlay a[href]') && html.includes('stroke-dasharray:5 2'), `${name}: DEF-UX-012 modal link trap or non-color graph cue missing`);
  assert(!html.includes('.sidebar>.brand') && html.includes('class="row between sidebar-head"') && html.includes('body.porcelain .sidebar.mobile-open .sidebar-head{display:flex}'), `${name}: DEF-UX-014 broken .sidebar>.brand selector or missing .sidebar-head rule`);
  assert(!html.includes('body.porcelain .main{grid-column:1;grid-row:3;width:100%;max-width:1440px;margin:0 auto;padding:32px max(22px,calc((100vw - 1440px)/2))'), `${name}: DEF-UX-015 Porcelain .main double-padding regression`);
  assert(!html.includes('.navlink .modnum{font:9px var(--mono);margin-left:auto;opacity:.7}'), `${name}: modnum 0.7 opacity contrast regression`);
  assert(script.includes('aria-hidden="true">${p[6]') && script.includes("aria-label=\"${esc(T('Search modules','Cari modul'))}\""), `${name}: mobile search aria-label or modnum aria-hidden missing`);
  runSmokeVm(script, name, concept);
}

console.log(`All ${files.length} FRAUDSHIELD HTML prototypes passed WCAG AA contrast, enum parity, CSV safety, and 18x6x4x2 render matrix.`);
