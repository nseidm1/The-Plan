// The plans view: one page over GET /api/plans (docs/EXPORT.md). Plain JS, no dependencies. It polls every few seconds and
// redraws only when the data (or the minute, for the "ago" words) changed, so nothing flashes; what the reader opened stays open.
const $ = (id) => document.getElementById(id);
const el = (tag, cls, text) => {
  const e = document.createElement(tag);
  if (cls) e.className = cls;
  if (text != null) e.textContent = text;
  return e;
};
let S = { now: Date.now() / 1000 },
  lastSig = '';
const PL_OPEN = new Set(); // (plans whose steps the reader opened; #open=<plan> opens one from the start, as the screenshots do)
for (const m of location.hash.matchAll(/open=([#\w.-]+)/g)) PL_OPEN.add(m[1]);
const PL_STATE = {
  running: ['Running', 'up'],
  paused: ['Paused', 'togo'],
  confirmed: ['Confirmed, not started', 'free'],
  draft: ['Draft: not confirmed', 'vio'],
  done: ['Done', 'up'],
  shelved: ['Shelved', 'free'],
};
const PL_MARK = { done: '✓', running: '▸', waiting: '‖', blocked: '!', pending: '·', dropped: '–' };
const plAgo = (t) => {
  const s = (S.now || Date.now() / 1000) - t;
  return s < 90
    ? 'just now'
    : s < 5400
      ? Math.round(s / 60) + ' min ago'
      : s < 172800
        ? Math.round(s / 3600) + ' h ago'
        : Math.round(s / 86400) + ' days ago';
};
function plCard(P, opt = {}) {
  const card = el('div', 'pl-card ' + P.state + (P.ready_to_close ? ' ready' : '') + (opt.held ? ' held' : ''));
  const c = P.count || {},
    total = (P.steps || []).length - (c.dropped || 0);
  const head = el('div', 'pl-head'),
    l = el('div');
  const t = el('div', 'eg-title');
  const [w, cls] = P.ready_to_close
    ? ['All steps done, ready to close', 'togo']
    : PL_STATE[P.state] || [P.state, 'free'];
  t.append(el('b', '', (P.num ? P.num + '. ' : '') + (P.title || P.plan)), el('span', 'chip ' + cls, w));
  l.append(
    t,
    el(
      'p',
      'hint',
      [P.file, P.confirmed ? 'confirmed ' + P.confirmed.slice(0, 90) : '', 'updated ' + plAgo(P.updated)]
        .filter(Boolean)
        .join(' · '),
    ),
  );
  head.append(l);
  if (total) head.append(el('div', 'pl-count', (c.done || 0) + ' of ' + total));
  card.append(head);
  if (opt.held) {
    // (a paused plan: its header, Next and Latest, nothing more)
    const nx = P.next || P.md_next;
    if (nx) {
      const r = el('p', 'say');
      r.append(el('b', '', 'Next: '), document.createTextNode(nx));
      card.append(r);
    }
    if (P.latest) card.append(el('p', 'hint', 'Latest: ' + P.latest.slice(0, 160)));
    return card;
  }
  if (P.outcome) {
    const r = el('p', 'say');
    r.append(el('b', '', 'Outcome: '), document.createTextNode(P.outcome));
    card.append(r);
  }
  if (total) {
    const bar = el('div', 'pl-bar');
    for (const k of ['done', 'running', 'waiting', 'blocked', 'pending'])
      if (c[k]) {
        const b = el('span', k);
        b.style.flexGrow = c[k];
        b.title = c[k] + ' ' + k;
        bar.append(b);
      }
    card.append(bar);
    const words = [
      ['done', 'done'],
      ['running', 'running'],
      ['waiting', 'waiting'],
      ['blocked', 'need you'],
      ['pending', 'to do'],
      ['dropped', 'dropped'],
    ]
      .filter(([k]) => c[k])
      .map(([k, n]) => c[k] + ' ' + n);
    card.append(el('p', 'hint pl-tally', words.join(' · ')));
  } else card.append(el('p', 'hint', 'No steps in its ledger yet.'));
  for (const s of (P.steps || []).filter((s) => s.status === 'running' || s.status === 'blocked')) {
    const r = el('p', 'pl-now ' + s.status);
    r.append(
      el('b', '', (s.status === 'blocked' ? 'Needs you: ' : 'Now: ') + s.id + ' ' + s.step),
      document.createTextNode(s.note ? ' · ' + s.note : ''),
    );
    card.append(r);
  }
  const nx = P.next || P.md_next;
  if (nx) {
    const r = el('p', 'say');
    r.append(el('b', '', 'Next: '), document.createTextNode(nx));
    card.append(r);
  }
  if (P.latest) {
    const k = P.plan + '#latest',
      r = el('p', 'hint pl-latest' + (PL_OPEN.has(k) ? ' open' : ''));
    r.title = 'Click to show it all';
    r.append(el('b', '', 'Latest: '), document.createTextNode(P.latest));
    r.addEventListener('click', () => {
      if (PL_OPEN.has(k)) PL_OPEN.delete(k);
      else PL_OPEN.add(k);
      r.classList.toggle('open');
    });
    card.append(r);
  }
  if (total) {
    const det = el('details', 'fr-more');
    det.open = opt.openSteps || PL_OPEN.has(P.plan);
    det.addEventListener('toggle', () => {
      if (det.open) PL_OPEN.add(P.plan);
      else PL_OPEN.delete(P.plan);
    });
    det.append(el('summary', '', 'Every step (' + total + ')'));
    let group = null;
    for (const s of P.steps) {
      if ((s.group || '') !== group) {
        group = s.group || '';
        if (group) det.append(el('p', 'eyebrow pl-group', group));
      }
      const r = el('div', 'pl-step ' + s.status);
      r.append(el('span', 'mk', PL_MARK[s.status] || '·'), el('span', 'id', s.id));
      const body = el('span', 'tx');
      body.append(document.createTextNode(s.step));
      if (s.note) body.append(el('small', '', s.note));
      r.append(
        body,
        el(
          'span',
          'st',
          (s.status === 'blocked' ? 'needs you' : s.status) + (s.commit ? ' · ' + s.commit.slice(0, 8) : ''),
        ),
      );
      if (s.at) r.title = s.status + ' ' + plAgo(s.at);
      det.append(r);
    }
    card.append(det);
  }
  return card;
}
const plDate = (t) =>
  new Date(t * 1000).toLocaleDateString('en-GB', { day: 'numeric', month: 'short', year: 'numeric', timeZone: 'UTC' });
const plMonth = (t) =>
  new Date(t * 1000).toLocaleDateString('en-GB', { month: 'long', year: 'numeric', timeZone: 'UTC' });
// One compact row for a closed plan; a click opens it to the full card with every step (#open=<plan> opens it from the start).
function plRow(P) {
  const c = P.count || {},
    total = (P.steps || []).length - (c.dropped || 0);
  const det = el('details', 'pl-row ' + P.state);
  det.id = 'plan-' + P.plan;
  det.open = PL_OPEN.has(P.plan);
  const sum = el('summary');
  const [w, cls] = PL_STATE[P.state] || [P.state, 'free'];
  sum.append(
    el('span', 'num', P.num ? P.num + '.' : ''),
    el('b', 'ttl', P.title || P.plan),
    el('span', 'chip ' + cls, w),
    el('span', 'when', P.finished_at ? plDate(P.finished_at) : ''),
    el('span', 'k', (c.done || 0) + ' of ' + total),
    el('span', 'out', P.outcome || ''),
  );
  det.append(sum);
  const fill = () => {
    if (!det.querySelector('.pl-card')) det.append(plCard(P, { openSteps: true }));
  };
  if (det.open) fill();
  det.addEventListener('toggle', () => {
    if (det.open) {
      PL_OPEN.add(P.plan);
      fill();
    } else PL_OPEN.delete(P.plan);
  });
  return det;
}
// THE STATE CARD: what runs in the background right now (the export's `background`, docs/EXPORT.md): each agent at work with the
// plan steps it serves, each background shell (a wait that can never end is marked stale), each standing job and the wake loop.
// A dot says running (green), not running (red), stale (amber) or not checkable from here (grey). Folded until opened.
const ST_KIND = {
  agent: 'Agent',
  process: 'Process',
  shell: 'Shell task',
  job: 'Standing job',
  wake: 'Wake loop',
  error: 'Error',
};
function stCard(rows) {
  const card = el('details', 'pl-card st-card');
  card.open = PL_OPEN.has('#state');
  card.addEventListener('toggle', () => {
    if (card.open) PL_OPEN.add('#state');
    else PL_OPEN.delete('#state');
  });
  const n = rows.filter((r) => r.kind !== 'error').length,
    nst = rows.filter((r) => r.stale).length;
  const head = el('summary', 'st-head'),
    t = el('div', 'st-title');
  t.append(
    el('b', '', 'State'),
    el('span', 'chip ' + (n ? 'up' : 'free'), n ? n + ' in the background' : 'nothing in the background'),
  );
  if (nst) t.append(el('span', 'chip togo', nst + ' stale'));
  head.append(
    t,
    el('p', 'hint', 'What runs in the background right now, what it is for, and the plan step it serves.'),
  );
  card.append(head);
  for (const r of rows) {
    const row = el('div', 'st-row');
    const dot = el('span', 'st-dot ' + (r.stale ? 'stale' : r.live === true ? 'on' : r.live === false ? 'off' : 'unk'));
    dot.title = r.stale
      ? 'stale'
      : r.live === true
        ? 'running'
        : r.live === false
          ? 'not running'
          : 'cannot be checked from here';
    const body = el('div', 'st-body'),
      top = el('p', 'st-top');
    top.append(el('span', 'chip free', ST_KIND[r.kind] || r.kind), el('b', '', ' ' + (r.what || r.id)));
    body.append(top);
    const steps = (r.steps || []).map(
      (s) => (s.num ? s.num + '. ' : '') + s.plan + ' ' + s.id + (s.status ? ' (' + s.status + ')' : ''),
    );
    const facts = [
      steps.length ? 'Steps: ' + steps.join(', ') : '',
      r.machine ? 'on ' + r.machine : '',
      r.since ? 'started ' + plAgo(r.since) : '',
    ].filter(Boolean);
    if (facts.length) body.append(el('p', 'hint', facts.join(' · ')));
    if (r.stale) body.append(el('p', 'st-stale', 'Stale: ' + r.stale));
    if (r.last) {
      const p = el('p', 'hint st-last');
      p.append(
        el('b', '', 'Log' + (r.log_at ? ' (' + plAgo(r.log_at) + ')' : '') + ': '),
        document.createTextNode(r.last),
      );
      body.append(p);
    }
    row.append(dot, body);
    card.append(row);
  }
  return card;
}

function render() {
  // (the export's own order is the dashboard's order: running, waiting, ready to close, held, then closed newest first)
  const all = S.plans || [];
  const live = all.filter((p) => !['done', 'shelved'].includes(p.state)),
    gone = all.filter((p) => ['done', 'shelved'].includes(p.state));
  const run = live.filter((p) => p.state === 'running' && !p.ready_to_close).length,
    ready = live.filter((p) => p.ready_to_close).length;
  $('pl-sub').textContent = all.length
    ? live.length +
      ' outstanding, ' +
      run +
      ' running, ' +
      (ready ? ready + ' ready to close, ' : '') +
      gone.length +
      ' done or shelved'
    : 'No plans yet.';
  const out = [];
  if (S.error) out.push(el('p', 'hint', 'The plans could not be read: ' + S.error + '. This may be out of date.'));
  if (S.background) out.push(stCard(S.background));
  for (const p of live) out.push(plCard(p, { held: p.state === 'paused' && !p.ready_to_close }));
  if (gone.length) {
    const det = el('details', 'fr-more pl-gone');
    det.open = PL_OPEN.has('#gone') || gone.some((p) => PL_OPEN.has(p.plan));
    det.addEventListener('toggle', () => {
      if (det.open) PL_OPEN.add('#gone');
      else PL_OPEN.delete('#gone');
    });
    det.append(el('summary', '', 'Done and shelved (' + gone.length + ')'));
    let month = null;
    for (const p of gone) {
      if (gone.length > 8) {
        const m = plMonth(p.finished_at || 0);
        if (m !== month) {
          month = m;
          det.append(el('p', 'eyebrow pl-group', m));
        }
      }
      det.append(plRow(p));
    }
    out.push(det);
  }
  $('pl-body').replaceChildren(...out);
}
async function poll() {
  try {
    const r = await fetch('api/plans', { cache: 'no-store' });
    const d = await r.json();
    if (!r.ok) throw new Error(d.error || r.status);
    const sig = JSON.stringify([d.plans, d.background]) + '/' + Math.floor(d.now / 60);
    S = d;
    if (sig !== lastSig) {
      lastSig = sig;
      render();
    }
  } catch (e) {
    S.error = String(e.message || e);
    lastSig = '';
    render();
  }
}
poll();
setInterval(poll, 4000);
