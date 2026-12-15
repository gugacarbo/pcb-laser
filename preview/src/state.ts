// Estado do simulador: carga (localStorage legado + query params), salvamento e URL.
// Formato da query (mesmo do preview em HTML): ?lock=0&poly_a=5&l1_p=3.5&bm_r=4&pw=1&rot=10&sel=bm&dist_d1=..
import {
  defaultState, DIST0, ELEMENT_KEYS, type SimState, type ElementKey, type Offsets,
} from './optics';

export const LS_KEY = 'lsu-optica-v1';
const CARD_LS_KEY = 'lsu-na-placa-open';

function numParam(params: URLSearchParams, k: string): number | null {
  const v = params.get(k);
  if (v === null || v.trim() === '' || isNaN(+v)) return null;
  return +v;
}
const isFiniteNum = (v: unknown): v is number => typeof v === 'number' && Number.isFinite(v);

function mergeStored(base: SimState, raw: unknown): SimState {
  if (!raw || typeof raw !== 'object') return base;
  const j = raw as Record<string, unknown>;
  const out: SimState = { ...base, off: { ...base.off }, dist: { ...base.dist } };
  const off = j.off as Partial<Record<ElementKey, Partial<Offsets>>> | undefined;
  if (off) {
    for (const k of ELEMENT_KEYS) {
      const o = off[k];
      if (!o) continue;
      out.off[k] = {
        a: isFiniteNum(o.a) ? o.a : 0,
        p: isFiniteNum(o.p) ? o.p : 0,
        r: isFiniteNum(o.r) ? o.r : 0,
      };
    }
  }
  for (const k of ['pw', 'd0', 'm2', 'wb', 'rot'] as const) {
    if (isFiniteNum(j[k])) out[k] = j[k] as number;
  }
  if (typeof j.lock === 'boolean') out.lock = j.lock;
  if (typeof j.sel === 'string' && (ELEMENT_KEYS as string[]).includes(j.sel)) out.sel = j.sel as ElementKey;
  const dist = j.dist as Partial<Record<'d1' | 'd12' | 'd2f', unknown>> | undefined;
  if (dist) {
    for (const k of ['d1', 'd12', 'd2f'] as const) {
      if (isFiniteNum(dist[k])) out.dist[k] = dist[k] as number;
    }
  }
  return out;
}

function applyQuery(st: SimState, search: string): SimState {
  const q = new URLSearchParams(search);
  const out: SimState = { ...st, off: { ...st.off }, dist: { ...st.dist } };
  for (const k of ELEMENT_KEYS) {
    const o = { ...out.off[k] };
    for (const f of ['a', 'p', 'r'] as const) {
      const v = numParam(q, `${k}_${f}`);
      if (v !== null) o[f] = v;
    }
    out.off[k] = o;
  }
  for (const k of ['pw', 'd0', 'm2', 'wb', 'rot'] as const) {
    const v = numParam(q, k);
    if (v !== null) out[k] = v;
  }
  const lk = q.get('lock');
  if (lk !== null) out.lock = !(lk === '0' || lk === 'false');
  const sel = q.get('sel');
  if (sel && (ELEMENT_KEYS as string[]).includes(sel)) out.sel = sel as ElementKey;
  for (const k of ['d1', 'd12', 'd2f'] as const) {
    const v = numParam(q, `dist_${k}`);
    if (v !== null) out.dist[k] = v;
  }
  return out;
}

/** Estado inicial: padrão -> localStorage (formato legado) -> query params (vence). */
export function loadState(): SimState {
  let st = defaultState();
  try {
    const raw = localStorage.getItem(LS_KEY);
    if (raw) st = mergeStored(st, JSON.parse(raw));
  } catch { /* armazenamento indisponível: segue com o padrão */ }
  try {
    st = applyQuery(st, window.location.search);
  } catch { /* sem location (SSR/teste): padrão */ }
  return st;
}

export function saveState(st: SimState): void {
  try { localStorage.setItem(LS_KEY, JSON.stringify(st)); } catch { /* cheio/bloqueado: ignora */ }
}

/** URL completa com o estado codificado em query params (só valores não-padrão). */
export function stateToUrl(st: SimState): string {
  const u = new URL(window.location.href);
  const set = (k: string, val: string, isDefault: boolean) => {
    if (isDefault) u.searchParams.delete(k); else u.searchParams.set(k, val);
  };
  const D = defaultState();
  for (const k of ELEMENT_KEYS) {
    for (const f of ['a', 'p', 'r'] as const) {
      set(`${k}_${f}`, String(st.off[k][f]), st.off[k][f] === 0);
    }
  }
  for (const k of ['pw', 'd0', 'm2', 'wb', 'rot'] as const) {
    const v = Math.round(st[k] * 100) / 100;
    set(k, String(v), v === D[k]);
  }
  set('lock', st.lock ? '1' : '0', st.lock === D.lock);
  set('sel', st.sel, st.sel === D.sel);
  for (const k of ['d1', 'd12', 'd2f'] as const) {
    set(`dist_${k}`, String(st.dist[k]), st.dist[k] === DIST0[k]);
  }
  return u.href;
}

export function syncURL(st: SimState): void {
  try { window.history.replaceState(null, '', stateToUrl(st)); } catch { /* file:// restrito: ignora */ }
}

export function loadCardOpen(): boolean {
  try { return localStorage.getItem(CARD_LS_KEY) !== '0'; } catch { return true; }
}
export function saveCardOpen(open: boolean): void {
  try { localStorage.setItem(CARD_LS_KEY, open ? '1' : '0'); } catch { /* ignora */ }
}

export async function copyText(text: string): Promise<boolean> {
  try {
    await navigator.clipboard.writeText(text);
    return true;
  } catch {
    try {
      const ta = document.createElement('textarea');
      ta.value = text;
      document.body.appendChild(ta);
      ta.select();
      const ok = document.execCommand('copy');
      ta.remove();
      return ok;
    } catch {
      return false;
    }
  }
}
