#!/usr/bin/env node
'use strict';

const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const assert = require('node:assert/strict');

const ROOT = path.resolve(__dirname, '..', '..');
const V10_PATH = path.join(ROOT, 'docs/design/prototypes/FRAUDSHIELD_v1.0_P_CARBON_RISK_TERMINAL.html');
const V11_PATH = path.join(ROOT, 'docs/design/prototypes/FRAUDSHIELD_v1.1_P_CARBON_RISK_TERMINAL.html');

const htmlV10 = fs.readFileSync(V10_PATH, 'utf8');
const htmlV11 = fs.readFileSync(V11_PATH, 'utf8');

function extractScript(html) {
  const m = html.match(/<script>([\s\S]*?)<\/script>/);
  assert(m, 'Missing <script> block');
  return m[1];
}

function makeFakeDom() {
  const listeners = {};
  const els = new Map();
  function mkEl(id = '', tag = 'div') {
    let _innerHTML = '';
    let _textContent = '';
    const el = {
      id,
      tagName: tag.toUpperCase(),
      className: '',
      hidden: false,
      disabled: false,
      inert: false,
      value: '',
      dataset: {},
      style: { setProperty() {}, removeProperty() {} },
      classList: {
        add(...c) { const s = new Set(el.className.split(/\s+/).filter(Boolean)); c.forEach(x => s.add(x)); el.className = [...s].join(' '); },
        remove(...c) { const s = new Set(el.className.split(/\s+/).filter(Boolean)); c.forEach(x => s.delete(x)); el.className = [...s].join(' '); },
        toggle(c, f) { const has = el.className.split(/\s+/).includes(c); const on = f === undefined ? !has : !!f; if (on) el.classList.add(c); else el.classList.remove(c); return on; },
        contains(c) { return el.className.split(/\s+/).includes(c); }
      },
      attributes: new Map(),
      setAttribute(k, v) { el.attributes.set(k, String(v)); },
      getAttribute(k) { return el.attributes.get(k) ?? null; },
      removeAttribute(k) { el.attributes.delete(k); },
      closest() { return null; },
      matches() { return false; },
      querySelector() { return null; },
      querySelectorAll() { return []; },
      focus() {},
      select() {},
      click() {},
      append() {},
      remove() {},
      addEventListener(type, fn) { (listeners[type] ||= []).push(fn); },
      getBoundingClientRect() { return { top: 100, left: 0, width: 200, height: 40 }; },
      get childNodes() { return _innerHTML ? [{}] : []; },
      get innerHTML() { return _innerHTML; },
      set innerHTML(v) {
        _innerHTML = String(v);
        const re = /id="([^"]+)"/g;
        let m;
        while ((m = re.exec(_innerHTML))) {
          if (!els.has(m[1])) els.set(m[1], mkEl(m[1], 'div'));
        }
      },
      get textContent() { return _textContent; },
      set textContent(v) { _textContent = String(v); },
      get isConnected() { return true; },
      contains() { return true; },
      scrollTop: 0,
      scrollLeft: 0
    };
    if (id) els.set(id, el);
    return el;
    if (id) els.set(id, el);
    return el;
  }

  const app = mkEl('app', 'div');
  const overlay = mkEl('overlay', 'div');
  const toast = mkEl('toast', 'div');
  const main = mkEl('main', 'main');

  const doc = {
    documentElement: { lang: 'en', dataset: {}, style: {} },
    body: { className: 'carbon', style: {}, append() {} },
    title: '',
    activeElement: null,
    hidden: false,
    getElementById(id) { return els.get(id) || null; },
    querySelector(sel) {
      if (sel === '#main') return els.get('main') || null;
      return null;
    },
    querySelectorAll() { return []; },
    createElement(tag) { return mkEl('', tag); },
    addEventListener(type, fn) { (listeners[type] ||= []).push(fn); }
  };

  const sandbox = {
    document: doc,
    window: {
      isSecureContext: false,
      innerHeight: 900,
      innerWidth: 1440,
      scrollY: 0,
      scrollTo() {},
      matchMedia: () => ({ matches: false, addEventListener() {} }),
      location: { hash: '' }
    },
    CSS: { escape: s => String(s).replace(/[^\w-]/g, '\\$&') },
    Intl,
    URL: { createObjectURL: () => 'blob:mock', revokeObjectURL() {} },
    Blob: class { constructor(parts) { this.parts = parts; } },
    setTimeout,
    clearTimeout,
    requestAnimationFrame: fn => { fn(16); return 1; },
    cancelAnimationFrame() {},
    console
  };
  sandbox.window.document = doc;
  sandbox.globalThis = sandbox;
  return { sandbox, doc, app, overlay, toast, els };
}

function boot(html) {
  const { sandbox, doc, app, overlay, toast, els } = makeFakeDom();
  const ctx = vm.createContext(sandbox);
  vm.runInContext(extractScript(html), ctx, { timeout: 5000 });
  return { ctx, doc, app, overlay, toast, els };
}

// 1. Static checks
assert(!/https?:\/\//i.test(htmlV11), 'v1.1 must be strictly offline with zero http(s) URLs');
assert(!/<link[^>]+rel=["']stylesheet["']/i.test(htmlV11), 'v1.1 must not load external stylesheets');
assert(!/<script[^>]+src=/i.test(htmlV11), 'v1.1 must not load external scripts');
assert(!/[\u{1F300}-\u{1FAFF}\u{2600}-\u{26FF}\u{2700}-\u{27BF}]/u.test(htmlV11.replace(/[\u2190-\u21FF\u2260-\u22FF]/g, '')),
  'v1.1 must not contain decorative emoji');

// 2. Contrast check on dark & light CSS tokens
function parseVars(cssBlock) {
  const vars = {};
  const re = /(--[a-z0-9-]+)\s*:\s*([^;]+);/gi;
  let m;
  while ((m = re.exec(cssBlock))) vars[m[1]] = m[2].trim();
  return vars;
}
function lum(hex) {
  const h = hex.replace('#', '');
  const full = h.length === 3 ? h.split('').map(c => c + c).join('') : h;
  const [r, g, b] = full.match(/../g).map(x => {
    const v = parseInt(x, 16) / 255;
    return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4);
  });
  return 0.2126 * r + 0.7152 * g + 0.0722 * b;
}
function cr(a, b) {
  const l1 = lum(a), l2 = lum(b);
  return (Math.max(l1, l2) + 0.05) / (Math.min(l1, l2) + 0.05);
}
const rootCss = htmlV11.match(/:root\s*\{([\s\S]*?)\}/)?.[1] || '';
const lightCss = htmlV11.match(/\[data-theme="light"\]\s*\{([\s\S]*?)\}/)?.[1] || '';
const darkV = parseVars(rootCss);
const lightV = parseVars(lightCss);
for (const [name, vars] of [['dark', darkV], ['light', lightV]]) {
  assert(cr(vars['--text'], vars['--bg']) >= 4.5, `${name} text/bg contrast < 4.5`);
  assert(cr(vars['--muted'], vars['--surface']) >= 4.5, `${name} muted/surface contrast < 4.5`);
  assert(cr(vars['--muted'], vars['--raised']) >= 4.5, `${name} muted/raised contrast < 4.5`);
  assert(cr(vars['--green'], vars['--greenbg']) >= 4.5, `${name} green/greenbg contrast < 4.5`);
  assert(cr(vars['--amber'], vars['--amberbg']) >= 4.5, `${name} amber/amberbg contrast < 4.5`);
  assert(cr(vars['--red'], vars['--redbg']) >= 4.5, `${name} red/redbg contrast < 4.5`);
  assert(cr(vars['--line-strong'], vars['--surface']) >= 3.0, `${name} line-strong/surface UI contrast < 3.0`);
}

// 3. Boot both v1.0 & v1.1 and compare immutable fixtures & csvCell/esc
const b10 = boot(htmlV10);
const b11 = boot(htmlV11);
const fix10 = JSON.stringify(vm.runInContext('FIX', b10.ctx));
const fix11 = JSON.stringify(vm.runInContext('FIX', b11.ctx));
assert.equal(fix11, fix10, 'FIX dataset in v1.1 must stay identical to v1.0 baseline');

assert.equal(vm.runInContext("csvCell('=cmd()')", b11.ctx), '"\'=cmd()"');
assert.equal(vm.runInContext("esc('<script>alert(1)</script>')", b11.ctx), '&lt;script&gt;alert(1)&lt;/script&gt;');

// 4. Unified UI component checks
const uiCheck = vm.runInContext(`
  ({
    hasAll: ['Button','IconButton','DisabledAction','Tag','Band','Panel','Metric','Field','Select','Tabs','Table','EmptyState','Skeleton','Dialog','Toast'].every(k => k in UI),
    bandSvg: ['LOW','MEDIUM','HIGH','CRITICAL','UNSCORED'].every(b => UI.Band(b).includes('<svg class="band-glyph"')),
    emptyHtml: UI.EmptyState({ title: 'T', desc: 'D' }).includes('empty-state'),
    skelHtml: UI.Skeleton({ kind: 'metrics' }).includes('aria-busy="true"')
  })
`, b11.ctx);
assert(uiCheck.hasAll, 'UI component API missing required primitives');
assert(uiCheck.bandSvg, 'UI.Band must include non-color SVG glyphs for every band');
assert(uiCheck.emptyHtml, 'UI.EmptyState missing class');
assert(uiCheck.skelHtml, 'UI.Skeleton missing aria-busy');

// 5. Matrix test: 18 screens x 6 roles x 4 states x 2 languages
const matrixCount = vm.runInContext(`
  (() => {
    let count = 0;
    const allPages = pages.map(p => p[0]);
    const roles = ['D','F','R','E','A','V'];
    const states = ['normal','loading','error','stale'];
    const langs = ['en','id'];
    for (const lang of langs) {
      for (const role of roles) {
        for (const viewState of states) {
          for (const page of allPages) {
            S.lang = lang;
            S.role = role;
            S.viewState = viewState;
            S.page = page;
            S.auth = page !== 'login';
            render(false);
            const target = page === 'login' ? document.getElementById('app') : (document.getElementById('workspace-slot') || document.getElementById('app'));
            const html = target.innerHTML;
            if (!html || html.length < 100) throw new Error('Empty render for ' + [lang, role, viewState, page].join('/'));
            if (/\\bNaN\\b/.test(html)) throw new Error('NaN leaked in ' + [lang, role, viewState, page].join('/'));
            count++;
          }
        }
      }
    }
    S = defaults();
    render(false);
    // Targeted render pipeline invariants
    const mountsBefore = RENDER_STATS.shellMounts;
    go('transactions');
    go('alerts');
    const skipsBefore = RENDER_STATS.noopSkips;
    render(false);
    const skipsAfter = RENDER_STATS.noopSkips;
    if (RENDER_STATS.shellMounts !== mountsBefore) throw new Error('Shell remounted unnecessarily during navigation');
    if (skipsAfter <= skipsBefore) throw new Error('Expected noopSkip on identical re-render');

    // FASE 3 checks: Navigation order, Flow 1/2/3 execution, Bulk Ack + Undo, Hash Sync
    const navOrder = pages.slice(0, 6).map(p => p[0]);
    if (navOrder.join(',') !== 'overview,transactions,alerts,cases,live,network') {
      throw new Error('Unexpected nav order: ' + navOrder.join(','));
    }
    // Flow 1: alerts -> triage CASE-A-301 -> pick Analyst 01 + quicknote + casequicksubmit -> checker approve
    S = defaults(); render(false);
    go('alerts');
    action('assign', 'TX-A-0104');
    action('pickassignee', 'Analyst 01');
    action('quicknote', '');
    action('casequicksubmit', '');
    if (ccur().state !== 'PENDING_APPROVAL') throw new Error('Flow 1 failed to reach PENDING_APPROVAL');
    action('checker', 'approve');
    if (ccur().state !== 'CLOSED') throw new Error('Flow 1 failed to close case');

    // Flow 2: highview
    S = defaults(); render(false);
    action('highview', '');
    if (S.page !== 'transactions' || S.filter !== 'high') throw new Error('Flow 2 failed highview');

    // Flow 3: live replay auto-start + window + extension + completion
    S = defaults(); render(false);
    go('live');
    action('replay', 'window'); // 12 -> 14
    action('replay', 'step');   // PAUSED_CAPACITY
    if (D().run !== 'PAUSED_CAPACITY') throw new Error('Flow 3 failed to reach PAUSED_CAPACITY');
    action('caprequest', '');
    action('capapprove', '');
    action('replay', 'window'); // 14 -> 16 STOPPED
    if (D().cursor !== 16 || D().run !== 'STOPPED') throw new Error('Flow 3 failed full completion: ' + D().cursor + '/' + D().run);

    // Bulk ack + Undo
    S = defaults(); render(false);
    go('alerts');
    action('alertall', '');
    action('ackbulk', '');
    if (D().ack.length === 0) throw new Error('Bulk ack did not acknowledge alerts');
    action('undo', '');
    if (D().ack.length !== 0) throw new Error('Undo did not restore prior ack state');

    return count;
  })()
`, b11.ctx);

assert(htmlV11.includes('data-rows="keyed"'), 'Missing keyed tbody support');
assert(htmlV11.includes('data-metric-val='), 'Missing metric delta attribute');
assert(htmlV11.includes('@container'), 'Missing container query support');
assert(htmlV11.includes('mobile-bottom'), 'Missing mobile bottom bar');
assert(htmlV11.includes('resp-table'), 'Missing responsive card table class');
assert(htmlV11.includes('pointer: coarse'), 'Missing coarse pointer rules');
assert(htmlV11.includes('overscroll-behavior'), 'Missing overscroll-behavior native feel');
assert(htmlV11.includes('safe-area-inset'), 'Missing safe-area insets');
assert(htmlV11.includes('SCROLL_POS'), 'Missing per-page scroll restoration');
assert(htmlV11.includes('ctx-menu'), 'Missing context menu');
assert(htmlV11.includes('id="replay-live"'), 'Missing aria-live polite replay announcement region');
assert(htmlV11.includes('forced-colors: active'), 'Missing forced-colors support');
assert(htmlV11.includes('scroll-padding-bottom'), 'Missing bottom sticky scroll padding');
assert(htmlV11.includes("d.selectedEntity === i ? '0' : '-1'"), 'Missing roving tabindex on network SVG graph');
assert(htmlV11.includes('startViewTransition'), 'Missing View Transitions API integration');
assert(htmlV11.includes('animateMetricsInWorkspace'), 'Missing delta metric count-up animation');
assert(htmlV11.includes('reduced-motion'), 'Missing reduced-motion setting & CSS class');
assert(htmlV11.includes('tab-hidden'), 'Missing tab-hidden pause guard for live pulse');
assert(htmlV11.includes('criticalPulse'), 'Missing single-iteration CRITICAL pulse');

console.log(`PASS verify-v11-carbon: ${matrixCount} matrix renders OK; FIX invariant matched v1.0; offline/security/contrast/UI API verified.`);
