#!/usr/bin/env node
'use strict';

const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const assert = require('node:assert/strict');

const ROOT = path.resolve(__dirname, '..', '..');
const V10_PATH = path.join(ROOT, 'docs/design/prototypes/FRAUDSHIELD_v1.0_P_CARBON_RISK_TERMINAL.html');
const V12_PATH = path.join(ROOT, 'docs/design/prototypes/FRAUDSHIELD_v1.4_P_CARBON_FROSTED_BENTO.html');

const htmlV10 = fs.readFileSync(V10_PATH, 'utf8');
const htmlV12 = fs.readFileSync(V12_PATH, 'utf8');

function extractScript(html) {
  const m = html.match(/<script>([\s\S]*?)<\/script>/);
  assert(m, 'Missing <script> block');
  return m[1];
}

function makeFakeDom() {
  const listeners = {};
  const els = new Map();

  function parseHtmlInto(parent, htmlStr) {
    // Lightweight recursive HTML-to-FakeNode parser supporting text & attributes for VM morphing verification
    parent._childNodes = [];
    const tokens = String(htmlStr).match(/<[^>]+>|[^<]+/g) || [];
    const stack = [parent];
    const voids = new Set(['INPUT', 'HR', 'BR', 'META', 'LINK', 'PATH', 'LINE', 'CIRCLE', 'POLYGON', 'RECT']);
    for (const tok of tokens) {
      const top = stack[stack.length - 1];
      if (!tok.startsWith('<')) {
        top._childNodes.push({ nodeType: 3, nodeValue: tok, replaceWith(n) { const i = top._childNodes.indexOf(this); if (i >= 0) top._childNodes[i] = n; }, cloneNode() { return { ...this }; }, remove() { const i = top._childNodes.indexOf(this); if (i >= 0) top._childNodes.splice(i, 1); } });
        continue;
      }
      if (tok.startsWith('</')) {
        if (stack.length > 1) stack.pop();
        continue;
      }
      const m = tok.match(/^<([a-zA-Z0-9-]+)([\s\S]*?)(\/?)>$/);
      if (!m) continue;
      const tag = m[1];
      const attrStr = m[2] || '';
      const selfClose = !!m[3] || voids.has(tag.toUpperCase());
      const node = mkEl('', tag);
      const attrRe = /([a-zA-Z0-9:-]+)(?:="([^"]*)")?/g;
      let am;
      while ((am = attrRe.exec(attrStr))) {
        const k = am[1], v = am[2] ?? '';
        node.setAttribute(k, v);
        if (k === 'id' && v) els.set(v, node);
      }
      node._parent = top;
      top._childNodes.push(node);
      if (!selfClose) stack.push(node);
    }
  }

  function walk(node, pred, out = []) {
    for (const c of node._childNodes || []) {
      if (c.nodeType === 1) {
        if (pred(c)) out.push(c);
        walk(c, pred, out);
      }
    }
    return out;
  }

  function matchSimple(node, sel) {
    return sel.split(',').some(part => {
      const s = part.trim();
      if (s === '.tablewrap' || s === '.graphbox' || s === '.navscroll' || s === '.metric') {
        return node.classList.contains(s.slice(1));
      }
      if (s === '.metric[data-delta]') return node.classList.contains('metric') && node.hasAttribute('data-delta');
      if (s === 'strong') return node.tagName === 'STRONG';
      if (s === 'tr[data-row-key]') return node.tagName === 'TR' && node.hasAttribute('data-row-key');
      return false;
    });
  }

  function mkEl(id = '', tag = 'div') {
    let _innerHTML = '';
    let _textContent = '';
    const attrs = new Map();
    const el = {
      id,
      nodeType: 1,
      tagName: tag.toUpperCase(),
      className: '',
      hidden: false,
      disabled: false,
      inert: false,
      checked: false,
      type: '',
      value: '',
      _parent: null,
      _childNodes: [],
      dataset: new Proxy({}, {
        get(_, prop) { const k = 'data-' + String(prop).replace(/[A-Z]/g, c => '-' + c.toLowerCase()); return attrs.get(k); },
        set(_, prop, val) { const k = 'data-' + String(prop).replace(/[A-Z]/g, c => '-' + c.toLowerCase()); el.setAttribute(k, val); return true; }
      }),
      style: { setProperty() {}, removeProperty() {} },
      classList: {
        add(...c) { const s = new Set(el.className.split(/\s+/).filter(Boolean)); c.forEach(x => s.add(x)); el.className = [...s].join(' '); attrs.set('class', el.className); },
        remove(...c) { const s = new Set(el.className.split(/\s+/).filter(Boolean)); c.forEach(x => s.delete(x)); el.className = [...s].join(' '); attrs.set('class', el.className); },
        toggle(c, f) { const has = el.className.split(/\s+/).includes(c); const on = f === undefined ? !has : !!f; if (on) el.classList.add(c); else el.classList.remove(c); return on; },
        contains(c) { return el.className.split(/\s+/).includes(c); }
      },
      get attributes() { return [...attrs.entries()].map(([name, value]) => ({ name, value })); },
      hasAttribute(k) { return attrs.has(k); },
      setAttribute(k, v) {
        attrs.set(k, String(v));
        if (k === 'class') el.className = String(v);
        if (k === 'id') { el.id = String(v); els.set(el.id, el); }
        if (k === 'value') el.value = String(v);
        if (k === 'type') el.type = String(v);
        if (k === 'disabled') el.disabled = true;
        if (k === 'checked') el.checked = true;
      },
      getAttribute(k) { return attrs.get(k) ?? null; },
      removeAttribute(k) {
        attrs.delete(k);
        if (k === 'disabled') el.disabled = false;
        if (k === 'checked') el.checked = false;
      },
      closest() { return null; },
      matches() { return false; },
      querySelector(sel) { return walk(el, n => matchSimple(n, sel))[0] || null; },
      querySelectorAll(sel) { return walk(el, n => matchSimple(n, sel)); },
      focus() {},
      select() {},
      click() {},
      getBoundingClientRect() { return { left: 100, top: 100, bottom: 130, width: 120, height: 30 }; },
      append() {},
      appendChild(child) { child._parent = el; el._childNodes.push(child); return child; },
      replaceChildren(...nodes) { el._childNodes = []; nodes.forEach(n => el.appendChild(n)); },
      replaceWith(nextNode) {
        if (!el._parent) return;
        const i = el._parent._childNodes.indexOf(el);
        if (i >= 0) { nextNode._parent = el._parent; el._parent._childNodes[i] = nextNode; }
      },
      remove() {
        if (!el._parent) return;
        const i = el._parent._childNodes.indexOf(el);
        if (i >= 0) el._parent._childNodes.splice(i, 1);
      },
      cloneNode(deep = false) {
        const copy = mkEl('', el.tagName);
        for (const a of el.attributes) copy.setAttribute(a.name, a.value);
        if (deep) copy._childNodes = el._childNodes.map(c => { const cc = c.cloneNode(true); cc._parent = copy; return cc; });
        return copy;
      },
      addEventListener(type, fn) { (listeners[type] ||= []).push(fn); },
      getBoundingClientRect() { return { top: 100, left: 0, width: 200, height: 40 }; },
      get childNodes() { return el._childNodes; },
      get children() { return el._childNodes.filter(c => c.nodeType === 1); },
      get innerHTML() {
        if (el._childNodes.length) {
          return el._childNodes.map(c => c.nodeType === 3 ? c.nodeValue : `<${c.tagName.toLowerCase()}${c.attributes.map(a => ` ${a.name}="${a.value}"`).join('')}>${c.innerHTML}</${c.tagName.toLowerCase()}>`).join('');
        }
        return _innerHTML;
      },
      set innerHTML(v) {
        _innerHTML = String(v);
        parseHtmlInto(el, _innerHTML);
        const tc = walk(el, n => n.tagName === 'STRONG' || n.nodeType === 1);
        void tc;
      },
      get outerHTML() { return `<${el.tagName.toLowerCase()}${el.attributes.map(a => ` ${a.name}="${a.value}"`).join('')}>${el.innerHTML}</${el.tagName.toLowerCase()}>`; },
      get textContent() {
        if (el._childNodes.length) return el._childNodes.map(c => c.nodeType === 3 ? c.nodeValue : c.textContent).join('');
        return _textContent;
      },
      set textContent(v) { _textContent = String(v); el._childNodes = [{ nodeType: 3, nodeValue: _textContent }]; },
      get isConnected() { return true; },
      contains() { return true; },
      scrollTop: 0,
      scrollLeft: 0
    };
    if (el.tagName === 'TEMPLATE') {
      Object.defineProperty(el, 'content', { get() { return { get childNodes() { return el._childNodes; } }; } });
    }
    if (id) els.set(id, el);
    return el;
  }

  const app = mkEl('app', 'div');
  const overlay = mkEl('overlay', 'div');
  const ctxMenu = mkEl('ctx-menu', 'div');
  const selectPopover = mkEl('select-popover', 'div'); selectPopover.hidden = true;
  const toast = mkEl('toast', 'div');
  const replayLive = mkEl('replay-live', 'div');
  const main = mkEl('main', 'main');

  let rafClock = 0;
  let rafId = 0;
  const doc = {
    documentElement: { lang: 'en', dataset: {}, style: {} },
    body: { className: 'carbon', style: {}, append() {}, classList: { toggle() {} } },
    title: '',
    activeElement: null,
    hidden: false,
    getElementById(id) { return els.get(id) || null; },
    querySelector(sel) {
      if (sel === '#main') return els.get('main') || null;
      return null;
    },
    querySelectorAll(sel) {
      if (sel === '#workspace-slot tr[data-row-key]') {
        const ws = els.get('workspace-slot');
        return ws ? walk(ws, n => matchSimple(n, 'tr[data-row-key]')) : [];
      }
      return [];
    },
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
    URLSearchParams,
    URL: { createObjectURL: () => 'blob:mock', revokeObjectURL() {} },
    Blob: class { constructor(parts) { this.parts = parts; } },
    setTimeout,
    clearTimeout,
    requestAnimationFrame: fn => { rafClock += 120; rafId++; if (rafClock <= 1000) fn(rafClock); return rafId; },
    cancelAnimationFrame() {},
    console
  };
  sandbox.window.document = doc;
  sandbox.globalThis = sandbox;
  return { sandbox, doc, app, overlay, toast, ctxMenu, replayLive, els };
}

function boot(html) {
  const { sandbox, doc, app, overlay, toast, els } = makeFakeDom();
  const ctx = vm.createContext(sandbox);
  vm.runInContext(extractScript(html), ctx, { timeout: 5000 });
  return { ctx, doc, app, overlay, toast, els };
}

// 1. Static checks
assert(!/https?:\/\//i.test(htmlV12), 'v1.2 must be strictly offline with zero http(s) URLs');
assert(!/<link[^>]+rel=["']stylesheet["']/i.test(htmlV12), 'v1.2 must not load external stylesheets');
assert(!/<script[^>]+src=/i.test(htmlV12), 'v1.2 must not load external scripts');
assert(!/[\u{1F300}-\u{1FAFF}\u{2600}-\u{26FF}\u{2700}-\u{27BF}]/u.test(htmlV12.replace(/[\u2190-\u21FF\u2260-\u22FF]/g, '')),
  'v1.2 must not contain decorative emoji');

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
const rootCss = htmlV12.match(/:root\s*\{([\s\S]*?)\}/)?.[1] || '';
const lightCss = htmlV12.match(/\[data-theme="light"\]\s*\{([\s\S]*?)\}/)?.[1] || '';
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

// 3. Boot both v1.0 & v1.2 and compare immutable fixtures & csvCell/esc
const b10 = boot(htmlV10);
const b12 = boot(htmlV12);
const fix10 = JSON.stringify(vm.runInContext('FIX', b10.ctx));
const fix12 = JSON.stringify(vm.runInContext('FIX', b12.ctx));
assert.equal(fix12, fix10, 'FIX dataset in v1.2 must stay identical to v1.0 baseline');

assert.equal(vm.runInContext("csvCell('=cmd()')", b12.ctx), '"\'=cmd()"');
assert.equal(vm.runInContext("esc('<script>alert(1)</script>')", b12.ctx), '&lt;script&gt;alert(1)&lt;/script&gt;');

// 4. Unified UI component checks
const uiCheck = vm.runInContext(`
  ({
    hasAll: ['Button','IconButton','DisabledAction','Tag','Band','Panel','Metric','Field','Select','Tabs','Table','EmptyState','Skeleton','Dialog','Toast'].every(k => k in UI),
    bandSvg: ['LOW','MEDIUM','HIGH','CRITICAL','UNSCORED'].every(b => UI.Band(b).includes('<svg class="band-glyph"')),
    emptyHtml: UI.EmptyState({ title: 'T', desc: 'D' }).includes('empty-state'),
    skelHtml: UI.Skeleton({ kind: 'metrics' }).includes('aria-busy="true"')
  })
`, b12.ctx);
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

    // FASE 2 DOM morphing & Indonesian locale metric delta coverage
    S = defaults(); S.lang = 'id'; S.page = 'live'; render(false);
    const morphs0 = RENDER_STATS.domMorphs;
    const rows0 = RENDER_STATS.enteredRows;
    const deltas0 = RENDER_STATS.metricDeltas;
    action('replay', 'step');
    if (RENDER_STATS.domMorphs <= morphs0) throw new Error('Expected targeted DOM morph on live step');
    if (RENDER_STATS.enteredRows <= rows0) throw new Error('Expected keyed enteredRows tracking on new replay row');
    if (RENDER_STATS.metricDeltas <= deltas0) throw new Error('Expected metricDeltas tracking on live KPI update');
    const liveHtmlId = document.getElementById('workspace-slot').innerHTML;
    if (/NaN/.test(liveHtmlId)) throw new Error('NaN leaked after ID metric delta animation');

    // Negative Security & State Guard assertions (Code Review finding-01, finding-02, S2-1)
    // 1. Stale mode blocks casequicksubmit, ackbulk, undo
    S = defaults(); render(false);
    go('alerts');
    action('alertall', ''); action('ackbulk', '');
    const ackCountBeforeStale = D().ack.length;
    S.viewState = 'stale'; render(false);
    action('undo', '');
    if (D().ack.length !== ackCountBeforeStale) throw new Error('Stale mode allowed undo');
    action('assign', 'TX-A-0104');
    if (S.page !== 'alerts') throw new Error('Stale mode allowed assign navigation');
    S.viewState = 'normal'; go('cases'); action('pickassignee', 'Analyst 01'); action('quicknote', '');
    S.viewState = 'stale'; render(false);
    action('casequicksubmit', '');
    if (ccur().state === 'PENDING_APPROVAL') throw new Error('Stale mode allowed casequicksubmit');

    // 2. Role V (Auditor) cannot run caprequest, capapprove, undo, and 403 hides restricted content
    S = defaults(); render(false);
    go('live'); action('replay', 'window'); action('replay', 'step');
    S.role = 'V'; render(false);
    action('caprequest', '');
    if (D().capacityReq) throw new Error('Auditor role V allowed caprequest');
    D().capacityReq = true;
    action('capapprove', '');
    if (D().extension !== 0) throw new Error('Auditor role V allowed capapprove');
    S.role = 'D'; go('alerts'); action('ack', 'TX-A-0104');
    S.role = 'V'; render(false); action('undo', '');
    if (!D().ack.includes('TX-A-0104')) throw new Error('Auditor role V allowed undo');
    go('policies');
    const polV = document.getElementById('workspace-slot').innerHTML;
    if (!polV.includes('403 Forbidden')) throw new Error('Auditor role V should see 403 Forbidden on rule editor');
    S.role = 'F'; render(false);
    const pol403 = document.getElementById('workspace-slot').innerHTML;
    if (pol403.includes('POL-001')) throw new Error('403 page leaked restricted policy table underneath banner');

    // 3. Maker-Checker self-approval guard under Role R
    S = defaults(); S.role = 'R'; render(false);
    go('cases'); action('case', 'CASE-A-301'); action('pickassignee', 'Analyst 01'); action('quicknote', '');
    action('casequicksubmit', '');
    action('checker', 'approve');
    if (ccur().state !== 'PENDING_APPROVAL') throw new Error('Maker-checker failed: role R self-approved case');

    // 4. parseHash filter reset check
    window.location.hash = '#transactions?filter=high&q=MRC';
    parseHash();
    if (S.filter !== 'high' || S.query !== 'MRC') throw new Error('parseHash failed to parse query');
    window.location.hash = '#overview';
    parseHash();
    if (S.filter !== 'all' || S.query !== '') throw new Error('parseHash leaked prior filters on plain #overview');

    // 5. FASE B & C v1.2 checks: default live inspector, toggleinspector, selecttx, Bento overview, interactive charts/network
    S = defaults(); render(false);
    if (!S.inspectorOpen) throw new Error('Expected inspectorOpen to default true in v1.2');
    go('transactions');
    const txHtml = document.getElementById('workspace-slot').innerHTML;
    if (!txHtml.includes('inspector-pane') || !txHtml.includes('has-inspector')) throw new Error('Expected Live Side Inspector open on Transactions');
    action('selecttx', 'TX-A-0101');
    if (S.selected !== 'TX-A-0101') throw new Error('selecttx failed to update selected transaction');
    action('toggleinspector', '');
    if (S.inspectorOpen) throw new Error('toggleinspector failed to collapse inspector');
    go('alerts');
    action('toggleinspector', '');
    const alHtml = document.getElementById('workspace-slot').innerHTML;
    if (!alHtml.includes('inspector-pane')) throw new Error('Expected Alert Inspector pane when reopened on Alerts');
    go('overview');
    const ovHtml = document.getElementById('workspace-slot').innerHTML;
    if (!ovHtml.includes('bento') || !ovHtml.includes('chart-hit') || !ovHtml.includes('dist-band-HIGH') || !ovHtml.includes('metric-bar')) {
      throw new Error('Missing v1.2 Overview Bento / Interactive Chart / KPI micro-bar elements');
    }
    if (ovHtml.includes('<svg class="chart"') && ovHtml.includes('role="img"')) {
      throw new Error('trend() SVG must use role="group" instead of role="img" when containing focusable chart-hit controls');
    }
    action('quickfilter', 'HIGH');
    if (S.filter !== 'HIGH') throw new Error('dist-btn quickfilter HIGH failed');
    action('quickfilter', 'all');
    if (S.filter !== 'all') throw new Error('dist-btn quickfilter reset to all failed');
    go('transactions');
    const beforeStep = S.selected;
    if (!stepTableSelection(1) || S.selected === beforeStep) throw new Error('stepTableSelection failed to advance selection in Transactions');
    const inspStepHtml = document.getElementById('workspace-slot').innerHTML;
    if (!inspStepHtml.includes(S.selected)) throw new Error('Side inspector failed to reflect stepped transaction');
    go('alerts');
    S.role = 'V'; render(false);
    const alHtmlV = document.getElementById('workspace-slot').innerHTML;
    if (!alHtmlV.includes('data-act="assign"') || !/data-act="assign"[^>]*disabled/.test(alHtmlV)) {
      throw new Error('Alerts inspector Triage CTA must be disabled for role V');
    }
    S.role = 'D'; S.viewState = 'stale'; render(false);
    const alHtmlStale = document.getElementById('workspace-slot').innerHTML;
    if (!/data-act="assign"[^>]*disabled/.test(alHtmlStale)) {
      throw new Error('Alerts inspector Triage CTA must be disabled in stale mode');
    }
    S.viewState = 'normal';
    go('network');
    const netHtml = document.getElementById('workspace-slot').innerHTML;
    if (!netHtml.includes('edge-hot') || !netHtml.includes('network-view-panel')) {
      throw new Error('Missing v1.2 Network edge highlight or tabpanel wiring');
    }
    if (!netHtml.includes('net-hud') || !netHtml.includes('net-cam')) {
      throw new Error('Missing v1.2 Network camera pan/zoom HUD');
    }
    // 6. Phase 2-4 checks: UI.Select combobox, Motion tri-state, Spotlight casego, Gauge, Policies scrubber, Strategy frontier
    if (!document.getElementById('footer-slot').innerHTML.includes('motion-mode-btn')) {
      throw new Error('Missing custom UI.Select combobox trigger for motion-mode in HUD');
    }
    action('command', '');
    const cmdHtml = commandResults('CASE-');
    if (!cmdHtml.includes('data-act="casego"')) {
      throw new Error('Spotlight commandResults must return casego results for CASE- query');
    }
    action('casego', D().cases[0].id);
    if (dialogOpen || !document.getElementById('overlay').hidden || S.page !== 'cases') {
      throw new Error('casego must close Spotlight dialog and navigate to cases');
    }
    action('command', '');
    action('entitygo', FIX[S.scope][0].merchant);
    if (dialogOpen || !document.getElementById('overlay').hidden || S.page !== 'transactions') {
      throw new Error('entitygo must close Spotlight dialog and navigate to transactions');
    }
    const trig = document.getElementById('motion-mode-btn');
    openSelectPopover('motion-mode', trig);
    if (document.getElementById('select-popover').hidden) {
      throw new Error('openSelectPopover must open #select-popover');
    }
    selectPopoverChoose('motion-mode', 'full');
    if (S.motionMode !== 'full' || document.documentElement.dataset.motion !== 'full') {
      throw new Error('selectPopoverChoose must sync S.motionMode and <html data-motion>');
    }
    go('transactions');
    if (!document.getElementById('workspace-slot').innerHTML.includes('risk-gauge-svg')) {
      throw new Error('Missing calibrated riskGaugeSvg in Transaction inspector');
    }
    go('policies');
    if (!document.getElementById('workspace-slot').innerHTML.includes('policy-threshold-range')) {
      throw new Error('Missing live policy threshold range scrubber');
    }
    go('strategy');
    if (!document.getElementById('workspace-slot').innerHTML.includes('Cost frontier')) {
      throw new Error('Missing Strategy cost frontier SVG');
    }

    return count;
  })()
`, b12.ctx);

assert(htmlV12.includes('id="select-popover"'), 'Missing custom #select-popover listbox');
assert(htmlV12.includes('data-motion="full"'), 'Missing tri-state data-motion CSS scoping');
assert(htmlV12.includes('sash-handle'), 'Missing resizable split sash handle');
assert(htmlV12.includes('view-transition-name: fs-workspace'), 'Missing isolated workspace View Transition name');
assert(htmlV12.includes('syncGliders'), 'Missing FLIP glider syncGliders');

assert(htmlV12.includes('slideSheetUp'), 'Missing native mobile bottom sheet transition');
assert(htmlV12.includes('aria-controls="'), 'Missing aria-controls wiring on UI.Tabs');
assert(htmlV12.includes("removeAttribute('aria-activedescendant')"), 'Missing S4 empty command-query aria-activedescendant cleanup');
assert(htmlV12.includes('chart-crosshair'), 'Missing interactive chart crosshair SVG element');
assert(/\.banner\s*\{[\s\S]*display:\s*flex/.test(htmlV12), 'Missing .banner base CSS rules');
assert(htmlV12.includes('.banner.warn') && htmlV12.includes('.banner.bad'), 'Missing .banner semantic variant CSS rules');
assert(htmlV12.includes('.chart-tip .bad'), 'Missing .chart-tip .bad CSS rule');
assert(htmlV12.includes('button.btn--sm, button.inline, td button'), 'Missing coarse-pointer specificity rules for small/inline buttons');

assert(htmlV12.includes('data-rows="keyed"'), 'Missing keyed tbody support');
assert(htmlV12.includes('data-metric-val='), 'Missing metric delta attribute');
assert(htmlV12.includes('@container'), 'Missing container query support');
assert(htmlV12.includes('mobile-bottom'), 'Missing mobile bottom bar');
assert(htmlV12.includes('resp-table'), 'Missing responsive card table class');
assert(htmlV12.includes('pointer: coarse'), 'Missing coarse pointer rules');
assert(htmlV12.includes('overscroll-behavior'), 'Missing overscroll-behavior native feel');
assert(htmlV12.includes('safe-area-inset'), 'Missing safe-area insets');
assert(htmlV12.includes('SCROLL_POS'), 'Missing per-page scroll restoration');
assert(htmlV12.includes('ctx-menu'), 'Missing context menu');
assert(htmlV12.includes('id="replay-live"'), 'Missing aria-live polite replay announcement region');
assert(htmlV12.includes('forced-colors: active'), 'Missing forced-colors support');
assert(htmlV12.includes('scroll-padding-bottom'), 'Missing bottom sticky scroll padding');
assert(htmlV12.includes("d.selectedEntity === i ? '0' : '-1'"), 'Missing roving tabindex on network SVG graph');
assert(htmlV12.includes('startViewTransition'), 'Missing View Transitions API integration');
assert(htmlV12.includes('animateMetricsInWorkspace'), 'Missing delta metric count-up animation');
assert(htmlV12.includes('reduced-motion'), 'Missing reduced-motion setting & CSS class');
assert(htmlV12.includes('tab-hidden'), 'Missing tab-hidden pause guard for live pulse');
assert(htmlV12.includes('criticalPulse'), 'Missing single-iteration CRITICAL pulse');

assert(htmlV12.includes('--glass-bento:'), 'Missing v1.4 Option B --glass-bento token');
assert(htmlV12.includes('--glass-inner:'), 'Missing v1.4 Option B --glass-inner semi-solid token');
assert(htmlV12.includes('--glass-specular:'), 'Missing v1.4 Option B --glass-specular token');
assert(htmlV12.includes('--ambient-bg:'), 'Missing v1.4 Option B --ambient-bg token');
assert(htmlV12.includes('prefers-reduced-transparency: reduce'), 'Missing prefers-reduced-transparency fallback');
assert(htmlV12.includes('FRAUDSHIELD / v1.4 / FROSTED BENTO'), 'Missing v1.4 Frosted Bento identity');

console.log(`PASS verify-v14-carbon: ${matrixCount} matrix renders OK; FIX invariant matched v1.0; offline/security/contrast/UI API/Option-B Frosted Bento verified.`);
