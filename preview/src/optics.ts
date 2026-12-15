// Núcleo óptico do simulador LSU (Brother LU7176001) — matemática pura, sem DOM.
// Convenções: frame de saída (origem na boca da janela), vetores 2D {y,z}; y = avanço, z = cima.
// A placa (base) NÃO entra no traçado: o feixe é traçado até o espelho final, os focos X/Y
// são computados a partir das linhas, e só então a placa é assentada no foco mais baixo.

export interface Vec { y: number; z: number }
export const v = (y: number, z: number): Vec => ({ y, z });
export const add = (a: Vec, b: Vec): Vec => v(a.y + b.y, a.z + b.z);
export const sub = (a: Vec, b: Vec): Vec => v(a.y - b.y, a.z - b.z);
export const mul = (a: Vec, k: number): Vec => v(a.y * k, a.z * k);
export const dot = (a: Vec, b: Vec): number => a.y * b.y + a.z * b.z;
export const len = (a: Vec): number => Math.hypot(a.y, a.z);
export const nrm = (a: Vec): Vec => mul(a, 1 / len(a));
export const rot = (a: Vec, t: number): Vec => v(a.y * Math.cos(t) - a.z * Math.sin(t), a.y * Math.sin(t) + a.z * Math.cos(t));
export const perp = (a: Vec): Vec => v(-a.z, a.y);

export const D2R = Math.PI / 180;
const TL = 5 * D2R;
export const C5 = Math.cos(TL), S5 = Math.sin(TL);
export const Z0 = 47.3;                 // tampa -> boca da janela (perpendicular à tampa)
export const LAM = 0.000405;            // 405 nm em mm
export const SCAN = 150;
const NIDX = 1.53;                      // índice das lentes plásticas (tiltF)
export const FOC = 18.2;                // boca -> plano focal na referência

/** (y, z da tampa) do frame da carcaça -> vetor no frame de saída. */
export function toOut(y: number, zl: number): Vec {
  const zz = zl + Z0;
  return v(y * C5 - zz * S5, y * S5 + zz * C5);
}
const proj = (p: Vec, o: Vec, d: Vec): Vec => add(o, mul(d, dot(sub(p, o), d)));
const upVec = (a: Vec): Vec => { const t = perp(a); return t.z < 0 || (t.z === 0 && t.y < 0) ? mul(t, -1) : t; };

// ---- referência (lsu_brother.py: BR, PROFILE, óptica) ----
export const PROFILE: Vec[] = [[-27, 0], [116, 0], [118, -10.4], [114.3, -20], [10, -47.3], [-18.5, -49], [-27, -36.2]]
  .map(([y, z]) => toOut(y, z!));
export const P0 = toOut(2.1, -7.3);
export const BM0 = toOut(108, -10.8);
export const FM0 = v(0, 14);
export const DIR1 = nrm(sub(BM0, P0));
export const DIR2 = nrm(sub(FM0, BM0));
export const DIR3 = v(0, -1);
const L10 = proj(toOut(59.3, -9.4), P0, DIR1);
const L20 = proj(toOut(68.7, -19.3), BM0, DIR2);
export const r2 = (x: number): number => Math.round(x * 100) / 100;

export interface Distances { d1: number; d12: number; d2f: number }
/** Distâncias ao longo do feixe na Brother (polígono -> lente 1 -> lente 2 -> foco). */
export const DIST0: Distances = {
  d1: r2(len(sub(L10, P0))),
  d12: r2(len(sub(BM0, L10)) + len(sub(L20, BM0))),
  d2f: r2(len(sub(FM0, L20)) + 14 + FOC),
};
/** Potências focais das lentes calibradas pelas distâncias da tabela (lente fina, primeira ordem). */
export function lensF(ds: Distances): { f1: number; f2: number } {
  const s = ds.d1 + ds.d12;
  return { f1: ds.d12 + ds.d2f, f2: (s * ds.d2f) / (s + ds.d2f) };
}

export type ElementKey = 'poly' | 'l1' | 'bm' | 'l2' | 'fm';
export type ElementKind = 'poly' | 'lens' | 'mirror';
export interface ElementDef {
  k: ElementKey; n: string; c: Vec; a: Vec; tp: Vec; nrm: Vec | null;
  kind: ElementKind; t: number; h: number; ang: string; note: string;
}
const EL_DEFS: Omit<ElementDef, 'tp'>[] = [
  { k: 'poly', n: 'Polígono', c: P0, a: DIR1, nrm: null, kind: 'poly', t: 0, h: 0, ang: 'Inclinação do eixo, °',
    note: 'Inclinar o eixo gira o feixe o dobro. Deslocar o polígono move o objeto que a lente 2 projeta em Y.' },
  { k: 'l1', n: 'Lente 1', c: L10, a: DIR1, nrm: null, kind: 'lens', t: 7, h: 8, ang: 'Inclinação, °',
    note: 'Lente da varredura (f-θ em X). Ao longo do feixe ela muda o foco em X e a largura da linha.' },
  { k: 'bm', n: 'Espelho do fundo', c: BM0, a: DIR1, nrm: nrm(sub(DIR2, DIR1)), kind: 'mirror', t: 2, h: 8, ang: 'Inclinação, °',
    note: 'Um erro de inclinação θ desvia o feixe 2θ e leva o feixe para fora do centro da lente 2.' },
  { k: 'l2', n: 'Lente 2', c: L20, a: DIR2, nrm: null, kind: 'lens', t: 5, h: 10, ang: 'Inclinação, °',
    note: 'Lente tórica do avanço (Y). A altura do feixe nela desloca a linha; ao longo do feixe ela muda só o foco em Y.' },
  { k: 'fm', n: 'Espelho final', c: FM0, a: DIR2, nrm: nrm(sub(DIR3, DIR2)), kind: 'mirror', t: 2, h: 9, ang: 'Inclinação, °',
    note: 'Deslizar ao longo do feixe que chega é o lsu_fm_shift do CAD: o foco desce ~0,7 mm por mm.' },
];
export const EL: ElementDef[] = EL_DEFS.map((e) => ({ ...e, tp: upVec(e.a) }));
export const BYK: Record<ElementKey, ElementDef> = Object.fromEntries(EL.map((e) => [e.k, e])) as Record<ElementKey, ElementDef>;
export const ELEMENT_KEYS: ElementKey[] = ['poly', 'l1', 'bm', 'l2', 'fm'];

// ---- estado ----
export interface Offsets { a: number; p: number; r: number }
export interface SimState {
  off: Record<ElementKey, Offsets>;
  pw: number; d0: number; m2: number; wb: number;
  sel: ElementKey; lock: boolean; rot: number;
  dist: Distances;
}
export function defaultState(): SimState {
  const off = Object.fromEntries(EL.map((e) => [e.k, { a: 0, p: 0, r: 0 }])) as Record<ElementKey, Offsets>;
  return { off, pw: 0, d0: 50, m2: 1.5, wb: 30, sel: 'fm', lock: true, rot: 0, dist: { ...DIST0 } };
}
export const cloneState = (s: SimState): SimState => JSON.parse(JSON.stringify(s)) as SimState;

// ---- geometria das peças ----
export interface Geom { c: Vec; ax: Vec; n: Vec | null; r: number }
export function geo(e: ElementDef, st: SimState): Geom {
  const o = st.off[e.k];
  const c = add(add(e.c, mul(e.a, -o.a)), mul(e.tp, o.p));
  const r = o.r * D2R;
  const ax = rot(e.a, r);
  const n = e.nrm ? rot(e.nrm, r) : null;
  const rr = (st.rot || 0) * D2R; // rotação rígida do conjunto todo em torno do polígono
  return rr ? { c: add(P0, rot(sub(c, P0), rr)), r, ax: rot(ax, rr), n: n ? rot(n, rr) : null } : { c, r, ax, n };
}
function tiltF(f: number, phi: number, tang: boolean): number {
  const k = 1 + Math.sin(phi) ** 2 / (2 * NIDX);
  return tang ? (f * Math.cos(phi) ** 2) / k : f / k;
}

export interface Nominal { pts: Vec[]; arcs: number[]; hit: Record<'bm' | 'fm', number>; D: Vec }
/** Caminho nominal: do polígono (sem inclinação do eixo) pelos espelhos como estão. */
export function nominalPath(g: Record<ElementKey, Geom>, rotRad = 0): Nominal | null {
  let S0 = g.poly.c;
  let D = rot(DIR1, rotRad);
  const pts: Vec[] = [S0];
  const arcs: number[] = [0];
  const hit = {} as Record<'bm' | 'fm', number>;
  for (const k of ['bm', 'fm'] as const) {
    const N = g[k].n!;
    const dn = dot(D, N);
    if (Math.abs(dn) < 1e-9) return null;
    const t = dot(sub(g[k].c, S0), N) / dn;
    if (!(t > 0)) return null;
    const P = add(S0, mul(D, t));
    arcs.push(arcs[arcs.length - 1] + t);
    hit[k] = arcs[arcs.length - 1];
    pts.push(P);
    D = sub(D, mul(N, 2 * dn));
    S0 = P;
  }
  return { pts, arcs, hit, D };
}
function atArc(nom: Nominal, s: number): { p: Vec; d: Vec } {
  for (let i = 0; i < nom.pts.length - 1; i++) {
    if (s <= nom.arcs[i + 1]) {
      const d = nrm(sub(nom.pts[i + 1], nom.pts[i]));
      return { p: add(nom.pts[i], mul(d, s - nom.arcs[i])), d };
    }
  }
  return { p: add(nom.pts[nom.pts.length - 1], mul(nom.D, s - nom.arcs[nom.arcs.length - 1])), d: nom.D };
}

export interface Layout {
  g: Record<ElementKey, Geom>;
  order: ElementKey[];           // l1, bm, l2, fm por arco (só os atravessados pelo feixe, nessa ordem)
  nom: Nominal;
  zfNom: number;                 // z do ponto focal nominal (fallback quando um foco não existe)
}
const NOMREF = (() => {
  const st = defaultState();
  const g = Object.fromEntries(EL.map((e) => [e.k, geo(e, st)])) as Record<ElementKey, Geom>;
  return nominalPath(g)!;
})();

export function layout(st: SimState): Layout | null {
  const g = Object.fromEntries(EL.map((e) => [e.k, geo(e, st)])) as Record<ElementKey, Geom>;
  const ds = st.dist;
  const nom = st.lock ? nominalPath(g, (st.rot || 0) * D2R) : NOMREF;
  if (!nom) return null;
  const arcL: Record<ElementKey, number> = { poly: 0, l1: ds.d1, bm: nom.hit.bm, l2: ds.d1 + ds.d12, fm: nom.hit.fm };
  for (const k of ['l1', 'l2'] as const) {
    if (st.lock) {
      const o = st.off[k];
      const q = atArc(nom, arcL[k]);
      const r = o.r * D2R;
      g[k] = { c: add(q.p, mul(upVec(q.d), o.p)), r, ax: rot(q.d, r), n: null };
    } else {
      g[k] = geo(BYK[k], st);
      arcL[k] = (k === 'l1' ? ds.d1 : ds.d1 + ds.d12) - st.off[k].a;
    }
    if (!st.lock) { arcL.bm = NOMREF.hit.bm; arcL.fm = NOMREF.hit.fm; }
  }
  const order = (['l1', 'bm', 'l2', 'fm'] as ElementKey[]).sort((x, y) => arcL[x] - arcL[y]);
  const zfNom = atArc(nom, ds.d1 + ds.d12 + ds.d2f).p.z;
  return { g, order, nom, zfNom };
}

// ---- traçado (sem placa: termina no espelho final) ----
export interface Trace {
  ok: boolean;
  pts: Vec[];                    // polígono -> ... -> espelho final (sem o pouso)
  D: Vec;                        // direção final do feixe
  last: Vec;                     // ponto no espelho final
  miss: ElementKey[];
  g: Record<ElementKey, Geom>;
  f1: number; f2: number;
  idx: Partial<Record<ElementKey, number>>;
  h_l1?: number; h_l2?: number; s_bm?: number; s_fm?: number;
}
export function trace(st: SimState, extra: number, L: Layout): Trace {
  const g = L.g;
  const kp = 1 + st.pw / 100;
  const F = lensF(st.dist);
  const f1 = tiltF(F.f1 / kp, g.l1.r, false);
  const f2 = tiltF(F.f2 / kp, g.l2.r, true);
  let S0 = g.poly.c;
  let D = rot(DIR1, 2 * g.poly.r + extra + (st.rot || 0) * D2R);
  const pts: Vec[] = [S0];
  const info: Trace = { ok: false, pts, D, last: S0, miss: [], g, f1, f2, idx: {} };

  const lens = (gg: Geom, f: number, key: ElementKey, h: number): boolean => {
    const A = gg.ax, T = perp(A);
    const den = dot(D, A);
    const t = den === 0 ? -1 : dot(sub(gg.c, S0), A) / den;
    if (!(t > 0)) { info.miss.push(key); return false; }
    const P = add(S0, mul(D, t));
    const hh = dot(sub(P, gg.c), T);
    if (key === 'l1') info.h_l1 = hh; else info.h_l2 = hh;
    if (Math.abs(hh) > h / 2 - 0.3) info.miss.push(key);
    if (f) { const u = dot(D, T) / dot(D, A) - hh / f; D = nrm(add(A, mul(T, u))); }
    pts.push(P); info.idx[key] = pts.length - 1; S0 = P; return true;
  };
  const mir = (gg: Geom, key: ElementKey, h: number): boolean => {
    const N = gg.n!;
    const dn = dot(D, N);
    if (Math.abs(dn) < 1e-9) { info.miss.push(key); return false; }
    const t = dot(sub(gg.c, S0), N) / dn;
    if (!(t > 0)) { info.miss.push(key); return false; }
    const P = add(S0, mul(D, t));
    const sd = dot(sub(P, gg.c), perp(N));
    if (key === 'bm') info.s_bm = sd; else info.s_fm = sd;
    if (Math.abs(sd) > h / 2) info.miss.push(key);
    D = sub(D, mul(N, 2 * dn));
    pts.push(P); info.idx[key] = pts.length - 1; S0 = P; return true;
  };
  const step = (k: ElementKey): boolean => {
    if (k === 'l1') return lens(g.l1, 0, 'l1', 8);
    if (k === 'l2') return lens(g.l2, f2, 'l2', 10);
    if (k === 'bm') return mir(g.bm, 'bm', 8);
    return mir(g.fm, 'fm', 9);
  };
  const allOk = L.order.every(step);
  info.ok = allOk && D.z < -1e-6;
  info.D = D; info.last = S0;
  return info;
}

function xline(a: Vec, da: Vec, b: Vec, db: Vec): Vec | null {
  const den = da.y * db.z - da.z * db.y;
  if (Math.abs(den) < 1e-12) return null;
  const w = sub(b, a);
  const t = (w.y * db.z - w.z * db.y) / den;
  return add(a, mul(da, t));
}
function segX(a: Vec, b: Vec, c: Vec, d: Vec): { t: number; u: number } | null {
  const r = sub(b, a), s = sub(d, c);
  const den = r.y * s.z - r.z * s.y;
  if (Math.abs(den) < 1e-12) return null;
  const w = sub(c, a);
  const t = (w.y * s.z - w.z * s.y) / den;
  const u = (w.y * r.z - w.z * r.y) / den;
  return t > 1e-6 && t < 1 - 1e-6 && u >= 0 && u <= 1 ? { t, u } : null;
}
const EM = 0.006;

export interface ModelOk {
  ok: true;
  layout: Layout; trace: Trace; m1: Trace; m2: Trace;
  fx: Vec; fy: Vec | null; zb: number; land: Vec; D: Vec;
  dx: number; dy: number; jit: number; scale: number;
  zR: number; spot: (dd: number) => number;
  hitCase: boolean;
  cur: { d1: number; d12: number; d2f: number };
}
export interface ModelFail { ok: false; trace: Trace; layout: Layout | null }
export type ModelResult = ModelOk | ModelFail;

/**
 * Modelo completo: traça, computa os dois focos (independentes da placa) e assenta
 * a placa exatamente no foco mais baixo. dx/dy são então medidos contra essa placa.
 */
export function model(st: SimState): ModelResult {
  const L = layout(st);
  if (!L) {
    const g = Object.fromEntries(EL.map((e) => [e.k, geo(e, st)])) as Record<ElementKey, Geom>;
    return { ok: false, layout: null, trace: { ok: false, pts: [g.poly.c], D: DIR1, last: g.poly.c, miss: ['bm'], g, f1: 0, f2: 0, idx: {} } };
  }
  const c = trace(st, 0, L);
  if (!c.ok) return { ok: false, layout: L, trace: c };
  const D = c.D;
  const m1 = trace(st, EM, L);
  const m2 = trace(st, -EM, L);
  const fy = m1.ok && m2.ok ? xline(m1.last, m1.D, m2.last, m2.D) : null;
  const i1 = c.idx.l1!;
  // foco X: ponto a f1 da lente 1 ao longo do caminho traçado (extrapolando a perna final)
  const fx = ((): Vec => {
    let d = c.f1;
    for (let i = i1; i < c.pts.length - 1; i++) {
      const Lseg = len(sub(c.pts[i + 1], c.pts[i]));
      if (d <= Lseg) return add(c.pts[i], mul(nrm(sub(c.pts[i + 1], c.pts[i])), d));
      d -= Lseg;
    }
    return add(c.pts[c.pts.length - 1], mul(D, d));
  })();
  const zb = fy ? Math.min(fx.z, fy.z) : L.zfNom;
  const tLand = (zb - c.last.z) / D.z;
  const land = add(c.last, mul(D, tLand));
  const arcL1toFm = (() => { let s = 0; for (let i = i1; i < c.pts.length - 1; i++) s += len(sub(c.pts[i + 1], c.pts[i])); return s; })();
  const Lx2 = arcL1toFm + tLand;
  const dx = Lx2 - c.f1;
  const dy = fy ? -dot(sub(fy, land), D) : 0;
  const wAn = st.wb / 206265;
  const wa = trace(st, 2 * wAn, L);
  const wbT = trace(st, -2 * wAn, L);
  const landYat = (tr: Trace) => tr.last.y + tr.D.y * ((zb - tr.last.z) / tr.D.z);
  const jit = wa.ok && wbT.ok ? Math.abs(landYat(wa) - landYat(wbT)) * 1000 : NaN;
  const dL1 = (() => { let s = 0; for (let i = 0; i < i1; i++) s += len(sub(c.pts[i + 1], c.pts[i])); return s; })();
  const f = c.f1;
  const scale = (dL1 + Lx2 * ((f - dL1) / f)) / lensF(st.dist).f1;
  const ix = (k: ElementKey) => 1 + L.order.indexOf(k);
  const cumTo = (iTo: number) => { let s = 0; for (let i = 0; i < iTo; i++) s += len(sub(c.pts[i + 1], c.pts[i])); return s; };
  const cur = {
    d1: dL1,
    d12: cumTo(ix('l2')) - dL1,
    d2f: cumTo(c.pts.length - 1) - cumTo(ix('l2')) + tLand,
  };
  const zR = (Math.PI * (st.d0 / 2000) ** 2) / (st.m2 * LAM);
  const spot = (dd: number) => st.d0 * Math.sqrt(1 + (dd / zR) ** 2);
  const segs: Vec[] = [...c.pts, land];
  // carcaça: o feixe só pode sair pelo piso (segmentos 3-4 do perfil); cruzar outra parede é erro
  let hitCase = false;
  for (let i = 0; i < segs.length - 1; i++) {
    for (let j = 0; j < PROFILE.length; j++) {
      const a = PROFILE[j], b = PROFILE[(j + 1) % PROFILE.length];
      const x = segX(segs[i], segs[i + 1], a, b);
      if (!x) continue;
      if (!(i === segs.length - 2 && (j === 3 || j === 4))) hitCase = true;
    }
  }
  return { ok: true, layout: L, trace: c, m1, m2, fx, fy, zb, land, D, dx, dy, jit, scale, zR, spot, hitCase, cur };
}

/** Referência imutável (Brother, sem ajustes) — feixe fantasma e centro da placa. */
export const REF: ModelOk = (() => {
  const m = model(defaultState());
  if (!m.ok) throw new Error('modelo de referência inválido');
  return m;
})();

// ---- resolvedores (bisseção com várias raízes: fica a mais próxima do valor atual) ----
export function solveNearest(
  st: SimState,
  set: (t: SimState, v: number) => void,
  fn: (m: ModelResult) => number,
  lo: number, hi: number, prefer: number,
): number | null {
  const N = 80;
  const roots: number[] = [];
  let pa = lo;
  let fa = fn(model((() => { const t = cloneState(st); set(t, lo); return t; })()));
  for (let i = 1; i <= N; i++) {
    const b = lo + ((hi - lo) * i) / N;
    const fb = fn(model((() => { const t = cloneState(st); set(t, b); return t; })()));
    if (isFinite(fa) && isFinite(fb) && fa * fb <= 0) {
      let a = pa, x = b, ya = fa;
      for (let j = 0; j < 50; j++) {
        const mid = (a + x) / 2;
        const ym = fn(model((() => { const t = cloneState(st); set(t, mid); return t; })()));
        if (!isFinite(ym)) break;
        if (ya * ym <= 0) x = mid; else { a = mid; ya = ym; }
      }
      roots.push((a + x) / 2);
    }
    pa = b; fa = fb;
  }
  if (!roots.length) return null;
  roots.sort((x, y) => Math.abs(x - prefer) - Math.abs(y - prefer));
  return roots[0];
}

// ---- formatação (pt-BR) ----
export const fmtSigned = (x: number, d = 2): string => (x >= 0 ? '+' : '−') + Math.abs(x).toFixed(d).replace('.', ',');
export const fmtNum = (x: number, d = 2): string => x.toFixed(d).replace('.', ',');
