import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import {
  BYK, C5, DIR1, EL, FOC, PROFILE, REF, S5,
  add, cloneState, defaultState, dot, fmtSigned, geo, len, model, mul, nrm, perp, rot, r2, solveNearest, sub, v,
  type ElementKey, type ModelResult, type Offsets, type SimState, type Vec,
} from './optics';
import { copyText, loadState, saveState, stateToUrl, syncURL } from './state';
import { Panel, type SolverMsg } from './components/Panel';
import { ResultsCard } from './components/ResultsCard';

interface View { s: number; ox: number; oy: number }
type Drag =
  | { kind: 'pan'; x: number; y: number; ox: number; oy: number }
  | { kind: 'el'; k: ElementKey; x: number; y: number; orig: Offsets; s: number };

const clamp = (x: number, a: number, b: number) => Math.max(a, Math.min(b, x));

export default function App() {
  const [state, setState] = useState<SimState>(() => loadState());
  const stateRef = useRef(state);
  stateRef.current = state;
  const histRef = useRef<string[]>([]);
  const [view, setView] = useState<View>({ s: 4, ox: 0, oy: 0 });
  const viewRef = useRef(view);
  viewRef.current = view;
  const [size, setSize] = useState({ w: 0, h: 0 });
  const sizeRef = useRef(size);
  sizeRef.current = size;
  const stageRef = useRef<HTMLElement>(null);
  const svgRef = useRef<SVGSVGElement>(null);
  const dragRef = useRef<Drag | null>(null);
  const [panning, setPanning] = useState(false);
  const [smsg, setSmsg] = useState<SolverMsg | null>(null);

  const result: ModelResult = useMemo(() => model(state), [state]);
  const rotRad = (state.rot || 0) * (Math.PI / 180);

  const push = useCallback(() => {
    histRef.current.push(JSON.stringify(stateRef.current));
    if (histRef.current.length > 200) histRef.current.shift();
  }, []);
  const mutate = useCallback((fn: (s: SimState) => void) => {
    setState((prev) => { const n = cloneState(prev); fn(n); return n; });
  }, []);

  // persistência + URL (pula a primeira montagem: a URL de abertura já traz o estado)
  const firstSync = useRef(true);
  useEffect(() => {
    if (firstSync.current) { firstSync.current = false; return; }
    saveState(state);
    syncURL(state);
  }, [state]);

  // vista: tamanho do palco (ResizeObserver pode não disparar em aba oculta — medir direto
  // no DOM quando o estado ainda está zerado mantém fit/zoom funcionando nesses casos)
  const stageSize = useCallback(() => {
    const r = stageRef.current?.getBoundingClientRect();
    return { w: r?.width || sizeRef.current.w, h: r?.height || sizeRef.current.h };
  }, []);
  useEffect(() => {
    const el = stageRef.current;
    if (!el) return;
    const b0 = el.getBoundingClientRect();
    if (b0.width && b0.height) setSize({ w: b0.width, h: b0.height });
    const ro = new ResizeObserver(() => {
      const b = el.getBoundingClientRect();
      setSize({ w: b.width, h: b.height });
    });
    ro.observe(el);
    return () => ro.disconnect();
  }, []);

  const fit = useCallback(() => {
    const { w: W, h: H } = stageSize();
    if (!W || !H) return;
    const ys = [...PROFILE.map((p) => p.y), -35, 125];
    const zs = [...PROFILE.map((p) => p.z), -FOC - 6, 5, result.ok ? result.zb - 2 : -FOC - 6];
    const y0 = Math.min(...ys), y1 = Math.max(...ys), z0 = Math.min(...zs), z1 = Math.max(...zs);
    const padT = W < 520 ? 88 : W < 600 ? 52 : 56;
    const padB = 54;
    const s = Math.min((W - 32) / (y1 - y0), (H - padT - padB) / (z1 - z0));
    setView({ s, ox: (W - (y1 - y0) * s) / 2 - y0 * s, oy: padT + z1 * s });
  }, [result, stageSize]);

  useEffect(() => { if (size.w && size.h) fit(); }, [size.w, size.h]); // eslint-disable-line react-hooks/exhaustive-deps

  const zoomAt = useCallback((k: number, px: number, py: number) => {
    setView((vw) => {
      const s = clamp(vw.s * k, 1, 4000);
      const kk = s / vw.s;
      return { s, ox: px - (px - vw.ox) * kk, oy: py - (py - vw.oy) * kk };
    });
  }, []);
  const panY = useCallback((dir: number) => {
    setView((vw) => ({ ...vw, oy: vw.oy + dir * Math.max(40, Math.round(sizeRef.current.h * 0.12)) }));
  }, []);

  useEffect(() => {
    const el = svgRef.current;
    if (!el) return;
    const h = (ev: WheelEvent) => {
      ev.preventDefault();
      const b = el.getBoundingClientRect();
      zoomAt(Math.exp(-ev.deltaY * 0.0015), ev.clientX - b.left, ev.clientY - b.top);
    };
    el.addEventListener('wheel', h, { passive: false });
    return () => el.removeEventListener('wheel', h);
  }, [zoomAt]);

  const undo = useCallback(() => {
    const prev = histRef.current.pop();
    if (prev) setState(JSON.parse(prev) as SimState);
  }, []);

  useEffect(() => {
    const h = (ev: KeyboardEvent) => {
      if ((ev.ctrlKey || ev.metaKey) && ev.key.toLowerCase() === 'z') { ev.preventDefault(); undo(); return; }
      const tgt = ev.target as HTMLElement | null;
      if (tgt?.closest('input,button,select,textarea')) return;
      if (ev.key === 'PageUp') { ev.preventDefault(); panY(-1); return; }
      if (ev.key === 'PageDown') { ev.preventDefault(); panY(1); return; }
      const st = stateRef.current;
      const sel = st.sel;
      const el = BYK[sel];
      const step = ev.shiftKey ? 1 : 0.1;
      const r = (x: number) => Math.round(x * 100) / 100;
      let mv: Vec | null = null;
      if (ev.key === 'ArrowLeft') mv = v(-step, 0);
      else if (ev.key === 'ArrowRight') mv = v(step, 0);
      else if (ev.key === 'ArrowUp') mv = v(0, step);
      else if (ev.key === 'ArrowDown') mv = v(0, -step);
      const rt = ev.key === '[' ? 0.05 : ev.key === ']' ? -0.05 : null;
      if (!mv && rt === null) return;
      ev.preventDefault();
      push();
      if (mv) {
        const m2 = st.rot ? rot(mv, -st.rot * (Math.PI / 180)) : mv;
        const na = clamp(r(st.off[sel].a - dot(m2, el.a)), -120, 120);
        const np = clamp(r(st.off[sel].p + dot(m2, el.tp)), -30, 30);
        mutate((s) => { s.off[sel].a = na; s.off[sel].p = np; });
      } else {
        mutate((s) => { s.off[sel].r = r(s.off[sel].r + rt!); });
      }
    };
    document.addEventListener('keydown', h);
    return () => document.removeEventListener('keydown', h);
  }, [mutate, panY, push, undo]);

  // ---- arrastar (peças e fundo) ----
  const onPointerDown = (e: React.PointerEvent<SVGSVGElement>) => {
    (document.activeElement as HTMLElement | null)?.blur?.();
    const svg = e.currentTarget;
    try { svg.setPointerCapture(e.pointerId); } catch { /* noop */ }
    const gEl = (e.target as Element).closest?.('[data-k]');
    if (gEl) {
      const k = gEl.getAttribute('data-k') as ElementKey;
      push();
      if (stateRef.current.sel !== k) mutate((s) => { s.sel = k; });
      dragRef.current = { kind: 'el', k, x: e.clientX, y: e.clientY, orig: { ...stateRef.current.off[k] }, s: viewRef.current.s };
    } else {
      dragRef.current = { kind: 'pan', x: e.clientX, y: e.clientY, ox: viewRef.current.ox, oy: viewRef.current.oy };
      setPanning(true);
    }
  };
  const onPointerMove = (e: React.PointerEvent<SVGSVGElement>) => {
    const drag = dragRef.current;
    if (!drag) return;
    const dx = e.clientX - drag.x, dy = e.clientY - drag.y;
    if (drag.kind === 'pan') {
      setView((vw) => ({ ...vw, ox: drag.ox + dx, oy: drag.oy + dy }));
      return;
    }
    const el = BYK[drag.k];
    let mv = v(dx / drag.s, -dy / drag.s);
    const rotDeg = stateRef.current.rot || 0;
    if (rotDeg) mv = rot(mv, -rotDeg * (Math.PI / 180));
    const na = clamp(Math.round((drag.orig.a - dot(mv, el.a)) * 100) / 100, -120, 120);
    const np = clamp(Math.round((drag.orig.p + dot(mv, el.tp)) * 100) / 100, -30, 30);
    mutate((s) => {
      s.off[drag.k].a = na; s.off[drag.k].p = np;
      if ((drag.k === 'l1' || drag.k === 'l2') && na !== drag.orig.a) s.lock = false; // arrastar lente ao longo do feixe libera a trava
    });
  };
  const endDrag = () => { dragRef.current = null; setPanning(false); };

  // ---- ações do painel ----
  const setOff = (k: ElementKey, f: keyof Offsets, val: number, withPush: boolean) => {
    if (withPush) push();
    mutate((s) => { s.off[k][f] = val; });
  };
  const solveFm = () => {
    const cur = stateRef.current;
    const m = model(cur);
    if (m.ok && Math.abs(m.dx) < 0.005) {
      mutate((s) => { s.sel = 'fm'; });
      setSmsg({ text: 'Já está focado em X.', kind: 'ok' });
      return;
    }
    const v = solveNearest(cur, (t, x) => { t.off.fm.a = x; }, (mm) => (mm.ok ? mm.dx : NaN), -50, 50, cur.off.fm.a);
    if (v === null) { setSmsg({ text: 'Não achei posição do espelho final que foque X na placa.', kind: 'bad' }); return; }
    push();
    mutate((s) => { s.sel = 'fm'; s.off.fm.a = r2(v); });
    setSmsg({ text: `Espelho final em ${fmtSigned(r2(v))} mm.`, kind: 'ok' });
  };
  const solveL2 = () => {
    const cur = stateRef.current;
    const m = model(cur);
    if (m.ok && Math.abs(m.dy - m.dx) < 0.005) {
      mutate((s) => { s.sel = 'l2'; });
      setSmsg({ text: 'Já está sem astigmatismo.', kind: 'ok' });
      return;
    }
    const v = solveNearest(cur, (t, x) => { t.off.l2.a = x; }, (mm) => (mm.ok ? mm.dy - mm.dx : NaN), -50, 50, cur.off.l2.a);
    if (v === null) { setSmsg({ text: 'Não achei posição da lente 2 que junte os focos.', kind: 'bad' }); return; }
    push();
    mutate((s) => { s.sel = 'l2'; s.off.l2.a = r2(v); });
    setSmsg({ text: `Lente 2 em ${fmtSigned(r2(v))} mm.`, kind: 'ok' });
  };
  const copyAdjustments = async (): Promise<string> => {
    const s = stateRef.current;
    const pecas: Record<string, unknown> = {};
    for (const k of Object.keys(s.off) as ElementKey[]) {
      const q = s.off[k];
      if (q.a || q.p || q.r) pecas[k] = { ao_longo_mm: q.a, altura_mm: q.p, inclinacao_graus: q.r };
    }
    const txt = JSON.stringify({ pecas, potencia_extra_pct: s.pw, lsu_fm_shift: s.off.fm.a }, null, 2);
    return (await copyText(txt)) ? 'Copiado.' : txt.replace(/\s+/g, ' ');
  };
  const exportQuery = async (): Promise<string> => {
    const url = stateToUrl(stateRef.current);
    try { window.history.replaceState(null, '', url); } catch { /* ignora */ }
    return (await copyText(url)) ? 'URL copiada.' : url;
  };

  // ---- desenho ----
  const X = (p: Vec) => view.ox + p.y * view.s;
  const Y = (p: Vec) => view.oy - p.z * view.s;
  const ptsStr = (pts: Vec[]) => pts.map((p) => `${X(p).toFixed(1)},${Y(p).toFixed(1)}`).join(' ');
  const rectPts = (c: Vec, a: Vec, b: Vec, wa: number, wb: number): string => ptsStr([
    add(add(c, mul(a, wa / 2)), mul(b, wb / 2)),
    add(add(c, mul(a, -wa / 2)), mul(b, wb / 2)),
    add(add(c, mul(a, -wa / 2)), mul(b, -wb / 2)),
    add(add(c, mul(a, wa / 2)), mul(b, -wb / 2)),
  ]);
  const g = result.layout?.g ?? Object.fromEntries(EL.map((e) => [e.k, geo(e, state)]));
  const zb = result.ok ? result.zb : -FOC;
  const bc = v(REF.land.y, zb - 0.8);
  const ghostPts = [...REF.trace.pts, REF.land];
  const landAt = (tr: { last: Vec; D: Vec }) => add(tr.last, mul(tr.D, (zb - tr.last.z) / tr.D.z));
  const beamPts = result.ok ? [...result.trace.pts, result.land] : result.trace.pts;
  const merExt = (tr: { pts: Vec[]; last: Vec; D: Vec }) => [...tr.pts, landAt(tr)];

  const mark = (p: Vec | null, label: string, dxl: number) => {
    if (!p) return null;
    const x = X(p), y = Y(p);
    return (
      <g key={label} style={{ pointerEvents: 'none' }}>
        <path d={`M${x - 6},${y}L${x},${y - 6}L${x + 6},${y}L${x},${y + 6}Z`} fill="var(--bg)" stroke="var(--beam)" strokeWidth={2} />
        <text className="lab" x={x + dxl} y={y + 4} textAnchor={dxl < 0 ? 'end' : 'start'}>{label}</text>
      </g>
    );
  };
  const lab = (p: Vec, t: string, dx: number, dy: number, anc?: 'start' | 'middle' | 'end') => (
    <text key={t} className="lab" x={X(p) + dx} y={Y(p) + dy} textAnchor={anc ?? 'middle'}>{t}</text>
  );

  return (
    <>
      <header>
        <h1>Percurso do laser na LSU</h1>
        <p>Corte lateral da Brother LU7176001 como no modelo do CAD. O feixe sai vertical, e a placa fica no plano focal.</p>
      </header>
      <main>
        <section id="stage" ref={stageRef} aria-label="Corte lateral da LSU com o feixe">
          <svg
            id="svg"
            className={panning ? 'pan' : undefined}
            role="img"
            aria-label="Desenho do caminho óptico"
            ref={svgRef}
            onPointerDown={onPointerDown}
            onPointerMove={onPointerMove}
            onPointerUp={endDrag}
            onPointerCancel={endDrag}
          >
            <polygon points={ptsStr(PROFILE)} fill="var(--case)" stroke="var(--line)" strokeWidth={1.5} style={{ pointerEvents: 'none' }} />
            <polygon points={rectPts(bc, v(1, 0), v(0, 1), 150, 1.6)} fill="var(--cu)" stroke="var(--line)" strokeWidth={1} style={{ pointerEvents: 'none' }} />
            <polyline points={ptsStr(ghostPts)} fill="none" stroke="var(--ghost)" strokeWidth={1.5} strokeDasharray="5 4" style={{ pointerEvents: 'none' }} />
            {EL.map((e) => {
              const q = g[e.k];
              const sw = state.sel === e.k ? 2.5 : 1.2;
              let shp: React.ReactNode;
              if (e.kind === 'poly') {
                const hd = rot(v(C5, S5), q.r + rotRad);
                const vd = perp(hd);
                shp = (<>
                  <polygon points={rectPts(q.c, hd, vd, 22, 2.5)} fill="var(--mirror)" stroke="var(--line)" strokeWidth={sw} />
                  <polygon points={rectPts(add(q.c, mul(vd, -2.6)), hd, vd, 9, 2.7)} fill="var(--line)" />
                </>);
              } else if (e.kind === 'lens') {
                shp = <polygon points={rectPts(q.c, q.ax, perp(q.ax), e.t, e.h)} fill="var(--glass)" fillOpacity={0.85} stroke="var(--line)" strokeWidth={sw} />;
              } else {
                const sd = perp(q.n!);
                const c2 = add(q.c, mul(q.n!, -e.t / 2));
                const p1 = add(q.c, mul(sd, e.h / 2));
                const p2 = add(q.c, mul(sd, -e.h / 2));
                shp = (<>
                  <polygon points={rectPts(c2, q.n!, sd, e.t, e.h)} fill="var(--mirror)" stroke="var(--line)" strokeWidth={sw} />
                  <line x1={X(p1)} y1={Y(p1)} x2={X(p2)} y2={Y(p2)} stroke="var(--line)" strokeWidth={2.2} />
                </>);
              }
              return (
                <g key={e.k} data-k={e.k} style={{ cursor: 'move' }}>
                  {shp}
                  <circle cx={X(q.c)} cy={Y(q.c)} r={16} fill="transparent" />
                </g>
              );
            })}
            {result.ok && result.m1.ok && result.m2.ok
              ? merExt(result.m1).slice(0, -1).map((_, i) => {
                  const m1e = merExt(result.m1), m2e = merExt(result.m2);
                  return <polygon key={i} points={ptsStr([m1e[i], m1e[i + 1], m2e[i + 1], m2e[i]])} fill="var(--beam)" fillOpacity={0.16} stroke="none" style={{ pointerEvents: 'none' }} />;
                })
              : null}
            <polyline points={ptsStr(beamPts)} fill="none" stroke="var(--beam)" strokeWidth={2.2} strokeLinejoin="round" style={{ pointerEvents: 'none' }} />
            {!result.ok ? (() => { const l = result.trace.pts[result.trace.pts.length - 1]; const dd = result.trace.D; const q = add(l, mul(dd, 40)); return <line x1={X(l)} y1={Y(l)} x2={X(q)} y2={Y(q)} stroke="var(--beam)" strokeWidth={2} strokeDasharray="3 3" style={{ pointerEvents: 'none' }} />; })() : null}
            {result.ok ? mark(result.fx, 'foco X', -10) : null}
            {result.ok ? mark(result.fy, 'foco Y', 10) : null}
            {lab(g.poly.c, 'polígono', 0, -16)}
            {lab(g.l1.c, 'lente 1', 0, -(BYK.l1.h / 2 * view.s) - 10)}
            {lab(g.bm.c, 'espelho do fundo', -14, -(4 * view.s) - 10, 'end')}
            {lab(g.l2.c, 'lente 2', 0, 5 * view.s + 20)}
            {lab(g.fm.c, 'espelho final', -14, -6, 'end')}
            {lab(bc, 'placa', -(75 * view.s) + 4, 22, 'start')}
          </svg>
          <div className="tools">
            <button id="fit" type="button" onClick={fit}>Ver tudo</button>
            <button id="zin" type="button" aria-label="Aproximar" onClick={() => { const ss = stageSize(); zoomAt(1.5, ss.w / 2, ss.h / 2); }}>+</button>
            <button id="zout" type="button" aria-label="Afastar" onClick={() => { const ss = stageSize(); zoomAt(1 / 1.5, ss.w / 2, ss.h / 2); }}>−</button>
            <button id="up" type="button" aria-label="Mover o conjunto para cima" title="Mover o conjunto para cima" onClick={() => panY(-1)}>↑</button>
            <button id="down" type="button" aria-label="Mover o conjunto para baixo" title="Mover o conjunto para baixo" onClick={() => panY(1)}>↓</button>
            <button id="zboard" type="button" onClick={() => {
              if (!result.ok) return;
              const sn = Math.max(viewRef.current.s, 40);
              const ss = stageSize();
              setView({ s: sn, ox: ss.w / 2 - result.land.y * sn, oy: ss.h / 2 + (result.land.z + 4) * sn });
            }}>Ver a placa</button>
            <label className="rotctl" title="Rotacionar o conjunto todo (em torno do polígono)">⟳
              <input type="range" id="rot" min={-30} max={30} step={0.1} value={state.rot} aria-label="Rotacionar o conjunto todo, graus"
                onPointerDown={push}
                onInput={(ev) => mutate((s) => { s.rot = +(ev.target as HTMLInputElement).value; })} />
              <span id="rotv">{`${state.rot.toFixed(1).replace('.', ',')}°`}</span>
            </label>
            <button id="undo" type="button" onClick={undo}>Desfazer</button>
          </div>
          <ResultsCard model={result} state={state} onCopyAdjustments={copyAdjustments} onExportQuery={exportQuery} />
          <div className="hint">Arraste uma peça para movê-la e o fundo para mover a vista; ↑ ↓ (ou PageUp/PageDown) movem o conjunto todo para cima e para baixo. A roda do mouse dá zoom. Com uma peça escolhida, as setas movem (Shift = 1 mm) e [ ] giram.</div>
        </section>
        <Panel
          state={state}
          onSelect={(k) => mutate((s) => { s.sel = k; })}
          onOffset={(k, f, val) => mutate((s) => {
            if ((k === 'l1' || k === 'l2') && f === 'a' && s.off[k].a !== val) s.lock = false;
            s.off[k][f] = val;
          })}
          onToggleLock={() => { push(); mutate((s) => { s.lock = !s.lock; }); }}
          onPush={push}
          onZeroPiece={() => { push(); mutate((s) => { s.off[s.sel] = { a: 0, p: 0, r: 0 }; }); }}
          onZeroAll={() => { push(); setState((prev) => ({ ...defaultState(), d0: prev.d0, m2: prev.m2, wb: prev.wb, sel: prev.sel })); }}
          onScenario780={() => { push(); setState((prev) => ({ ...defaultState(), d0: prev.d0, m2: prev.m2, wb: prev.wb, sel: prev.sel })); }}
          onScenario405={() => { push(); setState((prev) => ({ ...defaultState(), d0: prev.d0, m2: prev.m2, wb: prev.wb, sel: prev.sel, pw: 4 })); }}
          onPw={(v) => mutate((s) => { s.pw = v; })}
          onPwZero={() => { push(); mutate((s) => { s.pw = 0; }); }}
          onPremissa={(f, v) => mutate((s) => { s[f] = v; })}
          onPremissaReset={() => { push(); mutate((s) => { const D = defaultState(); s.d0 = D.d0; s.m2 = D.m2; s.wb = D.wb; }); }}
          onSolveFm={solveFm}
          onSolveL2={solveL2}
          solverMsg={smsg}
        />
      </main>
    </>
  );
}
