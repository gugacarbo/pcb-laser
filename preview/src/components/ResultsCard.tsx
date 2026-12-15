import { useState } from 'react';
import {
  BYK, SCAN, fmtNum, fmtSigned, type ModelResult, type SimState,
} from '../optics';
import { loadCardOpen, saveCardOpen } from '../state';

type Cls = 'ok' | 'warn' | 'bad' | '';
const clsOf = (v: number, a: number, b: number): Cls => (v < a ? 'ok' : v < b ? 'warn' : 'bad');

function resultsRows(m: Extract<ModelResult, { ok: true }>, st: SimState) {
  const zr = m.zR;
  const dfx = Math.abs(m.dx), dfy = Math.abs(m.dy), ast = Math.abs(m.dx - m.dy);
  const sx = m.spot(m.dx), sy = m.spot(m.dy);
  const tilt = (Math.atan2(m.D.y, -m.D.z) * 180) / Math.PI;
  const hl1 = Math.abs(m.trace.h_l1 ?? 0), hl2 = Math.abs(m.trace.h_l2 ?? 0);
  const where = (d: number) => (Math.abs(d) < 0.005 ? 'na placa' : `${d > 0 ? 'acima' : 'abaixo'} da placa`);
  const rows: [string, string, Cls, string][] = [
    ['Foco em X (varredura)', `${fmtSigned(m.dx)} mm`, clsOf(dfx, zr * 0.25, zr * 0.5), where(m.dx)],
    ['Foco em Y (avanço)', `${fmtSigned(m.dy)} mm`, clsOf(dfy, zr * 0.25, zr * 0.5), where(m.dy)],
    ['Astigmatismo (X − Y)', `${fmtNum(ast)} mm`, clsOf(ast, zr * 0.25, zr * 0.5), 'se passar de ~0,5 mm, ajuste a lente 2 ao longo do feixe'],
    ['Ponto na placa (X × Y)', `${Math.round(sx)} × ${Math.round(sy)} µm`, clsOf(Math.max(sx, sy) / st.d0, 1.1, 1.4), `Rayleigh ${fmtNum(zr, 1)} mm com M² ${fmtNum(st.m2, 1)}`],
    ['Largura da varredura', `${fmtNum(SCAN * m.scale, 1)} mm`, Math.abs(m.scale - 1) < 0.002 ? 'ok' : '', 'referência 150 mm; escala calibra no software'],
    ['Tremor entre faces', isNaN(m.jit) ? '—' : `${Math.round(m.jit)} µm`, clsOf(m.jit, 10, 25), `pico a pico, faces com ±${st.wb}″; some com o foco em Y na placa`],
    ['Feixe fora do centro da lente 1', `${fmtNum(hl1)} mm`, clsOf(hl1, 0.1, 0.2), 'tolerância ~±0,1 mm'],
    ['Feixe fora do centro da lente 2', `${fmtNum(hl2)} mm`, clsOf(hl2, 0.05, 0.1), 'tolerância ±0,05–0,1 mm'],
    ['Inclinação do feixe na placa', `${fmtNum(Math.abs(tilt))}°`, clsOf(Math.abs(tilt), 0.5, 2), 'o feixe deixa de cair vertical'],
  ];
  const alerts: [Cls, string][] = [];
  if (m.trace.miss.length) alerts.push(['bad', `O feixe passa fora da abertura de: ${m.trace.miss.map((k) => BYK[k].n.toLowerCase()).join(', ')}.`]);
  if (m.hitCase) alerts.push(['bad', 'O feixe atravessa a parede da carcaça antes de sair.']);
  return { rows, alerts, sx, sy };
}

export function SpotInset({ model, st }: { model: ModelResult; st: SimState }) {
  if (!model.ok) return <><b>Sem feixe na placa</b></>;
  const sx = model.spot(model.dx), sy = model.spot(model.dy);
  const sc = 1.1, w = 180, hh = 110, cx = w / 2, cy = hh / 2;
  const grid: React.ReactNode[] = [];
  for (let x = cx % (25 * sc); x < w; x += 25 * sc) grid.push(<line key={`v${x}`} x1={x} y1={0} x2={x} y2={hh} stroke="var(--rule)" />);
  for (let y = cy % (25 * sc); y < hh; y += 25 * sc) grid.push(<line key={`h${y}`} x1={0} y1={y} x2={w} y2={y} stroke="var(--rule)" />);
  const jy = isNaN(model.jit) ? 0 : (model.jit * sc) / 2;
  return (
    <>
      <b>Ponto na placa</b>
      <svg width={w} height={hh} viewBox={`0 0 ${w} ${hh}`} style={{ display: 'block', margin: '4px 0' }}>
        {grid}
        <ellipse cx={cx} cy={cy} rx={st.d0 * sc * 0.5} ry={st.d0 * sc * 0.5} fill="none" stroke="var(--ghost)" strokeDasharray="4 3" />
        {jy > 0.5 ? <rect x={cx - (sx * sc) / 2} y={cy - jy} width={sx * sc} height={2 * jy} fill="var(--beam)" fillOpacity={0.12} /> : null}
        <ellipse cx={cx} cy={cy} rx={(sx * sc) / 2} ry={(sy * sc) / 2} fill="var(--beam)" fillOpacity={0.35} stroke="var(--beam)" strokeWidth={1.5} />
      </svg>
      grade = pixel de 25 µm; tracejado = ponto ideal
    </>
  );
}

export function ResultsCard({
  model, state, onCopyAdjustments, onExportQuery,
}: {
  model: ModelResult;
  state: SimState;
  onCopyAdjustments: () => Promise<string>;
  onExportQuery: () => Promise<string>;
}) {
  const [open, setOpen] = useState<boolean>(() => loadCardOpen());
  const [copied, setCopied] = useState('');
  const [copiedQ, setCopiedQ] = useState('');
  const toggle = () => {
    setOpen((prev) => { saveCardOpen(!prev); return !prev; });
  };

  let rows: [string, string, Cls, string][] = [];
  let alerts: [Cls, string][] = [];
  if (model.ok) {
    const r = resultsRows(model, state);
    rows = r.rows; alerts = r.alerts;
  } else {
    alerts = [['bad', `O feixe não chega à placa: ${model.trace.miss.map((k) => BYK[k].n.toLowerCase()).join(', ') || 'sai para cima'} fora do caminho.`]];
  }

  return (
    <>
      <div id="card" className={open ? undefined : 'collapsed'} aria-label="Checagem na placa">
        <div className="cardhead">
          <h2>Na placa</h2>
          <button id="cardtoggle" type="button" aria-expanded={open} aria-controls="cardbody"
            title={open ? 'Recolher lista de checagem' : 'Expandir lista de checagem'}
            aria-label={open ? 'Recolher lista de checagem' : 'Expandir lista de checagem'}
            onClick={toggle}>▾</button>
        </div>
        <div id="cardbody">
          {model.ok ? (
            <ul id="res">
              {rows.map(([label, val, c, hint]) => (
                <li key={label}><span>{label}</span><span className={c}>{val}</span><small>{hint}</small></li>
              ))}
            </ul>
          ) : <ul id="res" />}
          <div id="alerts" aria-live="polite">
            {alerts.map(([c, text], i) => <p key={i} className={c}>{text}</p>)}
          </div>
          <div className="btns">
            <button id="copy" type="button" onClick={async () => setCopied(await onCopyAdjustments())}>Copiar ajustes</button>
            <span className="note">{copied}</span>
            <button id="copyq" type="button" onClick={async () => setCopiedQ(await onExportQuery())}>Exportar query</button>
            <span className="note">{copiedQ}</span>
          </div>
        </div>
      </div>
      <div id="inset" aria-live="polite">
        <SpotInset model={model} st={state} />
      </div>
    </>
  );
}
