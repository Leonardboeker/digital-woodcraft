// Team file viewer (Digital Woodcraft): draws a team file from exchange/ in the browser, without Rhino: the log, table
// and jig the team planned with, the operations it drew in their layer colours, and its robot program with a playhead.
// Everything comes from the team file (cell, op and task lines since v0.12; older files show the program only).
// URL: ?team=example  &src=owner/repo (read the file from that GitHub repository, branch main)  &t=0..1  &cam=x,y,z,tx,ty,tz
import * as THREE from './vendor/three.module.min.js';
import { OrbitControls } from './vendor/OrbitControls.js';
import { STLExporter } from './vendor/STLExporter.js';

const Q = new URLSearchParams(location.search);
const TEAM = (Q.get('team') || 'example').replace(/[^\w-]/g, '');   // a file name in exchange/, nothing else
const SRC = /^[\w-]+\/[\w.-]+$/.test(Q.get('src') || '') ? Q.get('src') : null;   // owner/repo, nothing else
const PAGES = location.hostname.endsWith('.github.io') ? location.hostname.split('.')[0] + '/' + location.pathname.split('/')[1] : null;
const REPO = SRC || PAGES;
const BASE = SRC ? `https://raw.githubusercontent.com/${SRC}/main/exchange/` : '../exchange/';
// tool numbers: 1 spindle, 2 chainsaw up to v0.13; since v0.14 the team file names them (readTeamFile, kinds)
let TOOL_KIND = { 1: 'spindle', 2: 'chainsaw' };
const TRAVEL = 100;   // mm/s and faster counts as travel (the master's approach speed)
const ORDER = ['Drill', 'Pocket', 'Contour', 'Slot', 'Slot_Inclined', 'Saw', 'NC', 'Moves'];
const GREY = [125, 128, 136];
const $ = id => document.getElementById(id);
// DOM from data only through text nodes: nothing from a file or the address is read as HTML
const el = (tag, props = {}, ...kids) => { const e = Object.assign(document.createElement(tag), props); e.append(...kids); return e; };
const rgb = c => `rgb(${c.map(Number).join(' ')})`;
const srgb = c => new THREE.Color().setRGB(c[0] / 255, c[1] / 255, c[2] / 255, THREE.SRGBColorSpace);
const clock = s => { s = Math.max(0, Math.round(s)); return String(Math.floor(s / 60)).padStart(2, '0') + ':' + String(s % 60).padStart(2, '0'); };
// no thousands separators: "1,821" reads as a decimal in German and Spanish
const num = (x, d = 0) => x.toLocaleString('en-US', { useGrouping: false, minimumFractionDigits: d, maximumFractionDigits: d });
const opType = layer => (String(layer).match(/^DW::(Slot_Inclined|Drill|Pocket|Contour|Saw|Slot)/i) || [])[1] || String(layer);

async function getJSON(url) {
  const r = await fetch(url, { cache: 'no-cache' });
  if (!r.ok) throw new Error(url + ': HTTP ' + r.status);
  return r.json();
}

// the lines the master adds to PRC's optional data: team text, "PRC <build>", cell, op and task lines (exchange/README.md)
function readTeamFile(prc) {
  const lines = Object.values((prc.data && prc.data.data) || {}).map(String);
  const json = s => { try { return JSON.parse(s); } catch { return null; } };
  // the team text without CR: a master opened from disk writes CRLF inside it
  const text = lines.filter(l => !/^(cell|op|task|PRC) /.test(l)).join('\n').replace(/\r/g, '');
  const val = (...rxs) => { for (const rx of rxs) { const m = text.match(rx); if (m) return parseFloat(m[1]); } return NaN; };
  const kinds = {};
  for (const [, kind, no] of text.matchAll(/^(spindle|chainsaw) tool (\d+),/gm)) kinds[no] = kind;
  return {
    text, name: (text.match(/^team (.+)$/m) || [])[1] || TEAM,
    prc: (lines.find(l => l.startsWith('PRC ')) || '').slice(4),
    cells: lines.filter(l => l.startsWith('cell {')).map(l => json(l.slice(5))).filter(c => c && c.view),
    oldCells: lines.filter(l => /^cell \w/.test(l)).length,
    ops: lines.filter(l => l.startsWith('op ')).map(l => json(l.slice(3))).filter(o => o && o.view),
    tasks: new Map(lines.filter(l => l.startsWith('task ')).map(l => json(l.slice(5))).filter(Boolean).map(o => [o.id, o])),
    // the tools: since v0.14 the tool set's lines (tools/README.md), up to v0.13 the master's own; TCP Z = spindle length, holder
    tool: { cutter: val(/^cutter (?:diameter )?([\d.]+) mm/m),
            tcp: val(/^spindle tool \d+, TCP X [-\d.]+ Y [-\d.]+ Z ([-\d.]+) mm/m, /spindle TCP ([\d.]+) mm/),
            length: val(/^cutter diameter .*?\bstickout ([\d.]+) mm/m, /cutter length ([\d.]+) mm/),
            bar: val(/^chainsaw tool .*?\bbar ([\d.]+) mm/m, /chainsaw bar ([\d.]+) mm/),
            holder: val(/^chainsaw tool \d+, TCP X [-\d.]+ Y [-\d.]+ Z ([-\d.]+) mm/m, /holder ([\d.]+) mm/),
            kerf: val(/kerf ([\d.]+) mm/) },
    kinds,
  };
}

// PRC "Serialize Commands" JSON -> tasks. Matrix layout as System.Numerics: rows 1-3 are the X, Y, Z axes of the target
// frame, row 4 its origin (mm, robot base frame). Z points from the tool tip towards the spindle.
function parseProgram(prc) {
  const tasks = [];
  const frame = m => {
    const e = k => m[k] ?? 0, z = new THREE.Vector3(e('m31'), e('m32'), e('m33'));
    return { p: new THREE.Vector3(e('m41'), e('m42'), e('m43')), z, q: new THREE.Quaternion().setFromRotationMatrix(new THREE.Matrix4().makeBasis(
      new THREE.Vector3(e('m11'), e('m12'), e('m13')), new THREE.Vector3(e('m21'), e('m22'), e('m23')), z)) };
  };
  (prc.payload || []).forEach((t, index) => {
    if (t.motionGroupTask) {
      const g = t.motionGroupTask, targets = [];
      for (const c of g.commands || []) {
        const m = c.linMotion || c.ptpMotion;
        if (m) targets.push(Object.assign(frame(m.target.position.matrix), { v: (m.target.speed || [0])[0], ptp: !!c.ptpMotion }));
        else if (c.axisMotion) targets.push({ joints: c.axisMotion.target.axisValues, v: (c.axisMotion.target.speed || [0])[0] });
      }
      tasks.push({ index, kind: 'motion', id: g.data && g.data.id, tool: String(g.toolId), targets });
    } else if (t.actionTask) {
      tasks.push({ index, kind: 'action', code: (t.actionTask.insertCodeAction || {}).code || [] });
    }
  });
  return tasks;
}

// Linear moves in program order, timed at their programmed speed (mm/s). Joint and point-to-point moves have no known
// path without the robot's kinematics: they take no time here and show as marks (PRC's own time is longer).
function timeline(tasks, opOf) {
  const segs = [];
  let prev = null, t = 0, joint = null;
  for (const task of tasks) {
    const op = opOf(task);
    if (task.kind === 'action') { prev = null; segs.push({ event: 'stop', task, op, t0: t, t1: t }); continue; }
    for (const tg of task.targets) {
      if (!tg.p || tg.ptp) {
        if (!joint) { joint = { event: 'joint', task, op, t0: t, t1: t, from: prev && prev.p, to: null }; segs.push(joint); }
        prev = tg.p ? Object.assign({ task }, tg) : null;
        if (tg.p) { joint.to = tg.p; joint = null; }
        continue;
      }
      if (joint) { joint.to = tg.p; joint = null; }
      if (prev) {
        const len = prev.p.distanceTo(tg.p), dt = tg.v > 0 ? len / tg.v : 0;
        const travel = prev.task !== task || tg.v >= TRAVEL;
        // backing out within about 45 deg of the tool axis cuts nothing: a retract, drawn and counted like travel.
        // shortcut: blind to tools whose axis is not the cut direction (the chainsaw's retract is caught by its speed)
        const along = len > 0 ? tg.p.clone().sub(prev.p).dot(tg.z) / len : 0;
        const retract = !travel && along > 0.7, plunge = !travel && along < -0.7;
        segs.push({ task, op, a: prev, b: tg, len, v: tg.v, t0: t, t1: t + dt, travel, retract, plunge });
        t += dt;
      }
      prev = Object.assign({ task }, tg);
    }
  }
  return { segs, total: t };
}

function meshFrom(view) {
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(view.v, 3));
  g.setIndex(view.t);
  g.computeVertexNormals();
  return g;
}

const points = flat => { const p = []; for (let i = 0; i + 2 < flat.length; i += 3) p.push(new THREE.Vector3(flat[i], flat[i + 1], flat[i + 2])); return p; };
const chain = p => p.slice(1).map((b, i) => [p[i], b]);

// one open cylinder per segment, merged: lines thick enough to read at any zoom
function tubes(pairs, r, sides = 8) {
  const pos = [], idx = [], d = new THREE.Vector3(), u = new THREE.Vector3(), w = new THREE.Vector3(), up = new THREE.Vector3();
  for (const [a, b] of pairs) {
    d.subVectors(b, a);
    const L = d.length();
    if (L < 1e-6) continue;
    d.divideScalar(L);
    up.set(0, 0, 1);
    if (Math.abs(d.z) > 0.9) up.set(1, 0, 0);
    u.crossVectors(d, up).normalize();
    w.crossVectors(d, u);
    const base = pos.length / 3;
    for (let k = 0; k < sides; k++) {
      const an = 2 * Math.PI * k / sides, c = Math.cos(an) * r, s = Math.sin(an) * r;
      for (const p of [a, b]) pos.push(p.x + u.x * c + w.x * s, p.y + u.y * c + w.y * s, p.z + u.z * c + w.z * s);
    }
    for (let k = 0; k < sides; k++) {
      const a0 = base + 2 * k, a1 = base + 2 * ((k + 1) % sides);
      idx.push(a0, a1, a0 + 1, a0 + 1, a1, a1 + 1);
    }
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  g.setIndex(idx);
  return g;
}

// stand-ins from the team's tool values: the spindle along the frame's Z, the chainsaw bar from the TCP (lower edge of the
// nose) back along -X with its height along +Y (README, tool 2)
function toolModel(kind, v) {
  const g = new THREE.Group();
  const steel = new THREE.MeshStandardMaterial({ color: srgb([110, 114, 122]), metalness: 0.5, roughness: 0.4 });
  const body = new THREE.MeshStandardMaterial({ color: srgb([205, 208, 214]), roughness: 0.5, transparent: true, opacity: 0.35, depthWrite: false });
  const along = (r, z0, z1, mat) => {
    const m = new THREE.Mesh(new THREE.CylinderGeometry(r, r, z1 - z0, 32), mat);
    m.rotation.x = Math.PI / 2;
    m.position.z = (z0 + z1) / 2;
    g.add(m);
  };
  if (kind === 'spindle') {
    const L = v.length || 100, T = v.tcp || 300;
    along((v.cutter || 10) / 2, 0, L, steel);
    along(16, L, L + 28, steel);
    along(45, L + 28, T, body);   // body diameter: a stand-in, not in the team file
    g.userData.top = new THREE.Vector3(0, 0, (L + 28 + T) / 2);
  } else {
    const B = v.bar || 450, H = 70, hold = v.holder || 350;
    const bar = new THREE.Mesh(new THREE.BoxGeometry(B, H, Math.max(2, v.kerf || 2)), steel);
    bar.position.set(-B / 2, H / 2, 0);
    const holder = new THREE.Mesh(new THREE.BoxGeometry(70, hold - H, 90), body);
    holder.position.set(-B, (hold + H) / 2, 0);
    g.add(bar, holder);
    g.userData.top = new THREE.Vector3(-B, (hold + H) / 2, 0);
  }
  g.visible = false;
  g.matrixAutoUpdate = false;
  return g;
}

async function teamList() {
  // on GitHub (Pages or ?src=) the API lists exchange/; on a local server its folder listing does
  try {
    if (REPO) return (await getJSON(`https://api.github.com/repos/${REPO}/contents/exchange`)).map(f => f.name);
    const r = await fetch('../exchange/', { cache: 'no-cache' });
    return r.ok ? [...(await r.text()).matchAll(/href="([\w-]+\.json)"/g)].map(m => m[1]) : [];
  } catch { return []; }
}

async function fillPicker() {
  const pick = $('team');
  const names = [...new Set([TEAM + '.json', ...(await teamList())])].filter(n => /^[\w-]+\.json$/.test(n)).sort();
  for (const n of names) pick.append(new Option(n.replace(/\.json$/, ''), n.replace(/\.json$/, ''), false, n === TEAM + '.json'));
  pick.onchange = () => { const q = new URLSearchParams(SRC ? { src: SRC } : {}); q.set('team', pick.value); location.search = q; };
}

async function main() {
  const picker = fillPicker();   // first: another team can be picked even when this file cannot be shown
  const prc = await getJSON(BASE + TEAM + '.json');
  const file = readTeamFile(prc);
  if (Object.keys(file.kinds).length) TOOL_KIND = file.kinds;
  const tasks = parseProgram(prc);

  // operations: one row per kind, from the drawn objects and the program tasks the master tied to its rows
  const rows = new Map();
  const row = (name, color) => {
    if (!rows.has(name)) rows.set(name, { name, color: color || GREY, layers: new Set(), drawn: [], tasks: [] });
    return rows.get(name);
  };
  for (const o of file.ops) { const r = row(opType(o.layer), o.color); r.layers.add(o.layer); r.drawn.push(o); }
  const opOf = task => {
    if (task.op) return task.op;
    const t = file.tasks.get(task.id);
    const name = t ? String(t.op) : task.kind === 'action' ? 'Moves' : TOOL_KIND[task.tool] === 'chainsaw' ? 'Saw' : 'Spindle';
    task.op = row(name, t && t.color);
    if (task.kind === 'motion') task.op.tasks.push(task);
    return task.op;
  };
  const { segs, total } = timeline(tasks, opOf);
  const sorted = [...rows.values()].sort((a, b) => (ORDER.indexOf(a.name) + 99) % 99 - (ORDER.indexOf(b.name) + 99) % 99);

  // ---- 3D
  const view = $('view');
  const renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true, preserveDrawingBuffer: true });
  renderer.setPixelRatio(window.devicePixelRatio);
  view.prepend(renderer.domElement);
  const world = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(30, 1, 20, 80000);
  camera.up.set(0, 0, 1);
  const controls = new OrbitControls(camera, renderer.domElement);
  const hemi = new THREE.HemisphereLight(0xffffff, 0xc9c4bb, 1.8);
  hemi.position.set(0, 0, 1);
  const sun = new THREE.DirectionalLight(0xffffff, 1.6);
  sun.position.set(-0.4, -0.7, 1);
  world.add(hemi, sun);

  const tags = [];
  const tag = (text, pos, edge = '') => { const e = el('div', { className: 'tag ' + edge, textContent: text }); view.append(e); tags.push({ e, pos, text, edge: edge || null }); };
  const box = new THREE.Box3();
  for (const c of file.cells) {
    const g = meshFrom(c.view);
    const part = String(c.part);
    const mat = part === 'Stock'
      // light, see-through wood: the cuts inside the log keep their colour
      ? new THREE.MeshStandardMaterial({ color: srgb([214, 188, 150]), roughness: 0.95, transparent: true, opacity: 0.45, depthWrite: false, side: THREE.DoubleSide })
      : new THREE.MeshStandardMaterial({ color: srgb(part === 'Jig' ? [150, 150, 146] : [196, 196, 192]), roughness: 0.85 });
    const m = new THREE.Mesh(g, mat);
    if (part === 'Stock') m.renderOrder = 2;
    m.userData.stl = true;
    world.add(m, new THREE.LineSegments(new THREE.EdgesGeometry(g, 30), new THREE.LineBasicMaterial({ color: srgb(part === 'Stock' ? [140, 108, 70] : [95, 95, 92]) })));
    box.expandByObject(m);
  }
  // robot base marker at the world origin (the robot itself is in PRC, not here)
  const base = new THREE.Mesh(new THREE.CylinderGeometry(330, 330, 40, 48), new THREE.MeshStandardMaterial({ color: srgb([80, 84, 92]), roughness: 0.7 }));
  base.rotation.x = Math.PI / 2;
  base.position.z = 20;
  world.add(base);

  // drawn operations in their layer colours, robot paths per operation (feed in colour, travel and retracts thin grey)
  const moves = segs.filter(s => s.a);
  const feed = s => !s.travel && !s.retract;
  const travelMat = new THREE.MeshBasicMaterial({ color: srgb([88, 93, 104]) });
  const sawBar = file.tool.bar || 450;
  for (const r of sorted) {
    r.drawnGroup = new THREE.Group(); r.pathGroup = new THREE.Group();
    const col = new THREE.MeshBasicMaterial({ color: srgb(r.color) });
    const rb = new THREE.Box3();
    for (const o of r.drawn) {
      if (o.view.p) {
        const m = new THREE.Mesh(tubes(chain(points(o.view.p)), 2.6), col);
        r.drawnGroup.add(m); rb.expandByObject(m);
      } else if (o.view.v) {
        const g = meshFrom(o.view);
        const m = new THREE.Mesh(g, new THREE.MeshBasicMaterial({ color: srgb(r.color), transparent: true, opacity: 0.28, side: THREE.DoubleSide, depthWrite: false }));
        m.renderOrder = 3;
        r.drawnGroup.add(m, new THREE.LineSegments(new THREE.EdgesGeometry(g, 20), new THREE.LineBasicMaterial({ color: srgb(r.color) })));
        rb.expandByObject(m);
      }
    }
    const mine = moves.filter(s => s.op === r);
    const cuts = mine.filter(feed);
    r.feed = cuts.reduce((n, s) => n + s.len, 0);
    r.time = mine.reduce((n, s) => n + s.t1 - s.t0, 0);
    if (cuts.length) r.pathGroup.add(new THREE.Mesh(tubes(cuts.map(s => [s.a.p, s.b.p]), 1.6), new THREE.MeshBasicMaterial({ color: srgb(r.color).multiplyScalar(0.7) })));
    if (mine.length > cuts.length) r.pathGroup.add(new THREE.Mesh(tubes(mine.filter(s => !feed(s)).map(s => [s.a.p, s.b.p]), 0.8, 6), travelMat));
    // chainsaw cuts: the area the bar's lower edge sweeps, not only its nose (shortcut: straight moves, bar along -X)
    for (const s of cuts.filter(s => TOOL_KIND[s.task.tool] === 'chainsaw')) {
      const bx = new THREE.Vector3(-sawBar, 0, 0).applyQuaternion(s.a.q);
      const c = [s.a.p, s.a.p.clone().add(bx), s.b.p.clone().add(bx), s.b.p];
      const quad = new THREE.Mesh(new THREE.BufferGeometry().setFromPoints([c[0], c[1], c[2], c[0], c[2], c[3]]),
        new THREE.MeshBasicMaterial({ color: srgb(r.color), transparent: true, opacity: 0.12, side: THREE.DoubleSide, depthWrite: false }));
      quad.renderOrder = 3;
      r.pathGroup.add(quad);
    }
    if (rb.isEmpty() && r.pathGroup.children.length) rb.setFromObject(r.pathGroup);
    if (!rb.isEmpty() && r.name !== 'Moves') tag(r.name.replace('_', ' '), new THREE.Vector3((rb.min.x + rb.max.x) / 2, (rb.min.y + rb.max.y) / 2, rb.max.z + 60));
    for (const g of [r.drawnGroup, r.pathGroup]) g.traverse(o => { o.userData.stl = true; });
    world.add(r.drawnGroup, r.pathGroup);
    if (box.isEmpty() && !rb.isEmpty()) box.union(rb);
  }
  // joint and point-to-point moves: rings where the tool leaves and rejoins the drawn path; the path between is unknown
  const ringMat = new THREE.MeshBasicMaterial({ color: srgb([60, 64, 72]) });
  for (const s of segs.filter(s => s.event === 'joint')) for (const p of [s.from, s.to]) {
    if (!p) continue;
    const ring = new THREE.Mesh(new THREE.TorusGeometry(13, 2.6, 8, 32), ringMat);
    ring.position.copy(p);
    world.add(ring);
  }
  const tools = {};
  for (const id of new Set(tasks.filter(t => t.kind === 'motion').map(t => t.tool))) {
    if (!TOOL_KIND[id]) continue;
    tools[id] = toolModel(TOOL_KIND[id], file.tool);
    world.add(tools[id]);
  }
  const center = box.isEmpty() ? new THREE.Vector3(1800, 0, 800) : box.getCenter(new THREE.Vector3());
  tag('robot base (0, 0, 0)', new THREE.Vector3(0, 0, 90), 'edge');
  const toolTag = { e: el('div', { className: 'tag' }), pos: new THREE.Vector3(), text: '' };
  view.append(toolTag.e); tags.push(toolTag);

  // ---- side
  const dl = (...pairs) => el('dl', {}, ...pairs.flatMap(([k, v]) => [el('dt', { textContent: k }), el('dd', {}, v)]));
  const say = (text, warn) => el('p', { className: 'say' + (warn ? ' warn' : ''), textContent: text });
  const teamLines = file.text.split('\n').filter(l => l && !l.startsWith('team '));
  $('s-team').append(dl(['Team', file.name], ['PRC build', file.prc || 'not in the file']), ...teamLines.map(l => say(l)));
  if (!file.prc) $('s-team').append(say('Saved before v0.11: no tool values from the cell check, no PRC build.', true));

  const head = el('tr', {}, el('th'), el('th', { textContent: 'Operation' }), el('th', { className: 'n', textContent: 'drawn' }),
    el('th', { className: 'n', textContent: 'tasks' }), el('th', { className: 'n', textContent: 'feed path' }), el('th', { className: 'n', textContent: 'time' }));
  $('ops').append(head);
  for (const r of sorted) {
    const box = el('input', { type: 'checkbox', checked: true });
    box.onchange = () => { r.on = box.checked; show(); };
    r.on = true;
    const layers = [...r.layers].join(', ');
    $('ops').append(el('tr', {}, el('td', {}, box),
      el('td', {}, el('span', { className: 'sw', style: 'background:' + rgb(r.color) }), r.name.replace('_', ' '), layers ? el('div', { className: 'sub', textContent: layers }) : ''),
      el('td', { className: 'n', textContent: r.drawn.length || '-' }), el('td', { className: 'n', textContent: r.tasks.length || '-' }),
      el('td', { className: 'n', textContent: r.feed ? num(r.feed / 1000, 2) + ' m' : '-' }), el('td', { className: 'n', textContent: r.time ? clock(r.time) : '-' })));
  }
  if (!file.ops.length) $('s-ops').append(say('This team file carries no drawn operations (saved before v0.12): only the robot paths show.', true));
  if (!file.tasks.size) $('s-ops').append(say('No task lines in the file: the paths are grouped by tool, not by operation.', true));
  const show = () => {
    for (const r of sorted) { r.drawnGroup.visible = r.on && $('show-drawn').checked; r.pathGroup.visible = r.on && $('show-paths').checked; }
    render();
  };
  $('show-drawn').onchange = $('show-paths').onchange = show;
  // download what the view shows as one binary STL (mm, robot base frame): the cell and the ticked curves, saw
  // surfaces and paths. The stand-in tool, the base marker, the joint rings and the labels stay out.
  $('stl').onclick = () => {
    const out = new THREE.Group();
    world.traverseVisible(o => {
      if (!o.isMesh || !o.userData.stl) return;
      const m = new THREE.Mesh(o.geometry);
      m.matrixAutoUpdate = false;
      m.matrix.copy(o.matrixWorld);
      out.add(m);
    });
    if (!out.children.length) return;
    out.updateMatrixWorld(true);
    const url = URL.createObjectURL(new Blob([new STLExporter().parse(out, { binary: true })], { type: 'model/stl' }));
    el('a', { href: url, download: TEAM + '_view.stl' }).click();
    setTimeout(() => URL.revokeObjectURL(url), 10000);
  };

  const lin = tasks.reduce((n, t) => n + (t.targets ? t.targets.filter(x => x.p && !x.ptp).length : 0), 0);
  const jnt = tasks.reduce((n, t) => n + (t.targets ? t.targets.filter(x => !x.p || x.ptp).length : 0), 0);
  const stops = tasks.filter(t => t.kind === 'action');
  const pathLen = moves.reduce((n, s) => n + s.len, 0), feedLen = moves.filter(feed).reduce((n, s) => n + s.len, 0);
  $('s-program').append(dl(['Targets', num(lin) + ' linear, ' + jnt + ' joint'], ['Linear path', num(pathLen / 1000, 1) + ' m, feed ' + num(feedLen / 1000, 1) + ' m'],
    ['Time', '≥ ' + clock(total)], ['Stops', String(stops.length)]),
    ...stops.map(s => say((s.code.find(c => c.startsWith('TPWrite')) || '').replace(/^TPWrite\s*"|";?$/g, ''))),
    say('The time is a lower bound: linear moves at their programmed speed, no acceleration, no joint moves. PRC simulates the real time and the robot at the operator laptop.'));

  const parts = p => file.cells.filter(c => c.part === p);
  if (file.cells.length) $('s-cell').append(dl(...['Stock', 'Table', 'Jig'].map(p => [p, parts(p).length ? parts(p).length + ' object' + (parts(p).length > 1 ? 's' : '') + ', '
    + num(parts(p).reduce((n, c) => n + c.view.t.length / 3, 0)) + ' triangles' : 'none'])), say('As the team had them in Rhino when it saved. The operator compares them with the real cell.'));
  else $('s-cell').append(say(file.oldCells ? 'This team file carries the cell only for Rhino (saved with v0.11): open it in the operator to see it.'
    : 'This team file carries no cell (saved before v0.11): only the robot paths show.', true));

  $('file').textContent = 'exchange/' + TEAM + '.json' + (SRC ? ' · ' + SRC + ', branch main' : '');
  await picker;

  // ---- timeline
  const T = Math.max(total, 1e-6);
  const runs = [];
  for (const s of segs) { const l = runs[runs.length - 1]; if (l && l.op === s.op) l.t1 = s.t1; else runs.push({ op: s.op, t0: s.t0, t1: s.t1 }); }
  for (const r of runs.filter(r => r.t1 > r.t0)) $('runs').append(el('div', { title: r.op.name, style: `flex:${r.t1 - r.t0};background:${rgb(r.op.color)}` }));
  for (const r of runs.filter(r => (r.t1 - r.t0) / T > 0.04)) $('names').append(el('span', { textContent: r.op.name.replace('_', ' '), style: `left:${100 * (r.t0 + r.t1) / 2 / T}%` }));
  for (const s of segs.filter(s => s.event)) {
    const m = el('div', { className: 'mark ' + s.event, style: `left:${100 * s.t0 / T}%` });
    if (s.event === 'stop') m.append(el('span', { textContent: 'stop' })); else m.title = 'joint move: path and time unknown without the robot';
    $('track').append(m);
  }
  // a name or stop label that would run into the one before it, or past the end of the track, stays hidden (short runs, small screens)
  function fitTrack() {
    const end = $('track').getBoundingClientRect().right + 16;
    for (const list of [$('names').children, [...$('track').querySelectorAll('.mark span')]]) {
      let right = -Infinity;
      for (const s of list) {
        s.style.visibility = '';
        const b = s.getBoundingClientRect();
        if (b.left < right + 4 || b.right > end) s.style.visibility = 'hidden'; else right = b.right;
      }
    }
  }
  fitTrack();
  window.addEventListener('resize', fitTrack);

  // ---- playhead
  const start = parseFloat(Q.get('t'));
  let t = Math.min(1, Math.max(0, Number.isFinite(start) ? start : 0.45)) * total, playing = false, last = 0;
  const pose = new THREE.Matrix4(), qa = new THREE.Quaternion(), pa = new THREE.Vector3(), one = new THREE.Vector3(1, 1, 1);
  function setTime(x) {
    t = Math.min(total, Math.max(0, x));
    $('clock').textContent = clock(t) + ' / ≥ ' + clock(total);
    $('head').style.left = (100 * t / T) + '%';
    if (!moves.length) { render(); return; }
    let lo = 0, hi = moves.length - 1;
    while (lo < hi) { const mid = (lo + hi) >> 1; if (moves[mid].t1 < t) lo = mid + 1; else hi = mid; }
    const s = moves[lo], k = s.t1 > s.t0 ? (t - s.t0) / (s.t1 - s.t0) : 1;
    pa.lerpVectors(s.a.p, s.b.p, k);
    qa.slerpQuaternions(s.a.q, s.b.q, k);
    pose.compose(pa, qa, one);
    for (const [id, m] of Object.entries(tools)) { m.visible = id === s.task.tool; if (m.visible) m.matrix.copy(pose); }
    const kind = TOOL_KIND[s.task.tool];
    toolTag.text = kind ? 'tool ' + s.task.tool + ': ' + kind : '';
    if (tools[s.task.tool]) toolTag.pos.copy(tools[s.task.tool].userData.top).applyMatrix4(pose);
    const k1 = s.op.tasks.indexOf(s.task) + 1;
    const line = (key, value) => el('div', {}, el('b', { textContent: key }), value);
    $('now').replaceChildren(line('op', s.op.name.replace('_', ' ') + (k1 ? ' · task ' + k1 + ' of ' + s.op.tasks.length : '')),
      line('tool', s.task.tool + (kind ? ' · ' + kind : '')), line('speed', s.v + ' mm/s · ' + (s.travel ? 'travel' : s.retract ? 'retract' : s.plunge ? 'plunge' : 'feed')),
      line('TCP', 'X ' + num(pa.x) + '  Y ' + num(pa.y) + '  Z ' + num(pa.z) + ' mm'));
    render();
  }
  const track = $('track');
  const scrub = e => { const r = track.getBoundingClientRect(); setTime((e.clientX - r.left) / r.width * total); };
  track.addEventListener('pointerdown', e => { scrub(e); track.setPointerCapture(e.pointerId); track.onpointermove = scrub; });
  track.addEventListener('pointerup', () => { track.onpointermove = null; });
  $('play').onclick = () => { playing = !playing; if (playing && t >= total) setTime(0); $('play').innerHTML = playing ? '&#10073;&#10073;' : '&#9654;'; last = performance.now(); if (playing) requestAnimationFrame(tick); };
  function tick(now) {
    if (!playing) return;
    setTime(t + (now - last) / 1000 * 20);   // 20 times real speed
    last = now;
    if (t >= total) { playing = false; $('play').innerHTML = '&#9654;'; }
    requestAnimationFrame(tick);
  }

  // ---- camera and drawing: from the robot's side and above, the whole cell in view
  const cam = (Q.get('cam') || '').split(',').map(Number);
  if (cam.length === 6 && cam.every(Number.isFinite)) { camera.position.set(cam[0], cam[1], cam[2]); controls.target.set(cam[3], cam[4], cam[5]); }
  else {
    const size = box.isEmpty() ? 1500 : box.getSize(new THREE.Vector3()).length();
    controls.target.copy(center);
    camera.position.copy(center).add(new THREE.Vector3(-0.55, -0.68, 0.48).multiplyScalar(size * 1.9));
  }
  controls.update();
  const v = new THREE.Vector3();
  function render() {
    const w = view.clientWidth, h = view.clientHeight;
    if (renderer.domElement.width !== Math.round(w * renderer.getPixelRatio())) renderer.setSize(w, h, false);
    camera.aspect = w / h;
    camera.updateProjectionMatrix();
    renderer.render(world, camera);
    for (const l of tags) {
      v.copy(l.pos).project(camera);
      const inside = v.z < 1 && Math.abs(v.x) < 1 && Math.abs(v.y) < 1;
      l.e.textContent = l.text;
      if (!inside && l.edge) {   // off screen: keep it at the edge, towards the point
        let dx = v.z > 1 ? -v.x : v.x, dy = v.z > 1 ? -v.y : v.y;
        const k = 0.86 / Math.max(Math.abs(dx), Math.abs(dy), 1e-6);
        dx *= k; dy *= k;
        l.e.textContent = (dx < 0 ? '← ' : '') + l.text + ' · ' + num(Math.hypot(center.x, center.y) / 1000, 1) + ' m from the cell' + (dx >= 0 ? ' →' : '');
        l.e.classList.add('out');
        l.e.style.display = '';
        l.e.style.left = Math.min(Math.max((dx + 1) / 2 * w, l.e.offsetWidth / 2 + 10), w - l.e.offsetWidth / 2 - 10) + 'px';
        l.e.style.top = Math.min(Math.max((1 - dy) / 2 * h, l.e.offsetHeight + 10), h - 10) + 'px';
        continue;
      }
      l.e.classList.remove('out');
      l.e.style.display = inside && l.text ? '' : 'none';
      if (inside) { l.e.style.left = (v.x + 1) / 2 * w + 'px'; l.e.style.top = (1 - v.y) / 2 * h + 'px'; }
    }
    // names that land on each other (two operations side by side): lift the later one above the earlier
    const placed = [];
    for (const l of tags) {
      if (l.e.style.display === 'none' || l.e.classList.contains('out')) continue;
      const bw = l.e.offsetWidth, bh = l.e.offsetHeight, x = parseFloat(l.e.style.left);
      let y = parseFloat(l.e.style.top);
      for (let k = 0; k < 6; k++) {
        const hit = placed.find(p => Math.abs(p.x - x) < (p.w + bw) / 2 && Math.abs(p.y - y) < bh);
        if (!hit) break;
        y = hit.y - bh - 2;
      }
      l.e.style.top = y + 'px';
      placed.push({ x, y, w: bw });
    }
  }
  controls.addEventListener('change', render);
  window.addEventListener('resize', render);
  show();
  setTime(t);
  window.dw = { setTime, camera, controls, render, total, rows: sorted, world };
  window.__ready = true;
}

main().catch(e => {
  const f = $('fail');
  f.textContent = 'The team file could not be shown: ' + (e && e.message ? e.message : e);
  f.style.display = 'block';
  window.__ready = 'error: ' + e;
});
