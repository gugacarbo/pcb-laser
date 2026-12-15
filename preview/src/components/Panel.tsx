import { BYK, ELEMENT_KEYS, fmtSigned, type ElementKey, type Offsets, type SimState } from '../optics';
import { NumField } from './NumField';

const CT: { k: keyof Offsets; label: string | null; hint: string | null; min: number; max: number; step: number }[] = [
  { k: 'a', label: 'Ao longo do feixe, mm', hint: '+ para a fonte', min: -120, max: 120, step: 0.05 },
  { k: 'p', label: 'Altura, perpendicular, mm', hint: '+ para cima', min: -30, max: 30, step: 0.01 },
  { k: 'r', label: null, hint: null, min: -15, max: 15, step: 0.01 },
];

function SliderCtl({
  id, label, hint, value, min, max, step, bipolar, onInput, onPush, onZero,
}: {
  id: string;
  label: string;
  hint?: string | null;
  value: number;
  min: number;
  max: number;
  step: number;
  bipolar: boolean;
  onInput: (v: number) => void;
  onPush: () => void;
  onZero?: () => void;
}) {
  return (
    <div className="ctl">
      <div className="head">
        <label htmlFor={id}>{label}{hint ? <small>{hint}</small> : null}</label>
        <NumField id={`n_${id}`} value={value} min={min} max={max} step={step} ariaLabel={label}
          onCommit={(v) => { onPush(); onInput(v); }} />
        {onZero ? (
          <button type="button" className={`zero${value === 0 ? ' off' : ''}`} onClick={onZero}
            title="Zerar este parâmetro" aria-label={`Zerar ${label}`}>×</button>
        ) : <span />}
      </div>
      <span className="swrap">
        <input type="range" id={id} name={id} min={min} max={max} step={step} value={value}
          aria-label={label}
          onPointerDown={onPush}
          onInput={(e) => onInput(+(e.target as HTMLInputElement).value)}
          onDoubleClick={() => { if (onZero) onZero(); }} />
        {bipolar ? <i className="ztick" /> : null}
      </span>
    </div>
  );
}

export interface SolverMsg { text: string; kind: 'ok' | 'bad' | '' }

export function Panel({
  state, onSelect, onOffset, onPush, onToggleLock, onZeroAll, onZeroPiece, onScenario780, onScenario405,
  onPw, onPwZero, onPremissa, onPremissaReset, onSolveFm, onSolveL2, solverMsg,
}: {
  state: SimState;
  onSelect: (k: ElementKey) => void;
  onOffset: (k: ElementKey, f: keyof Offsets, v: number) => void;
  onPush: () => void;
  onToggleLock: () => void;
  onZeroPiece: () => void;
  onZeroAll: () => void;
  onScenario780: () => void;
  onScenario405: () => void;
  onPw: (v: number) => void;
  onPwZero: () => void;
  onPremissa: (f: 'd0' | 'm2' | 'wb', v: number) => void;
  onPremissaReset: () => void;
  onSolveFm: () => void;
  onSolveL2: () => void;
  solverMsg: SolverMsg | null;
}) {
  const { sel } = state;
  const e = BYK[sel];
  const o = state.off[sel];
  const dirty = (k: ElementKey) => { const q = state.off[k]; return !!(q.a || q.p || q.r); };
  const pwOn = Math.round(state.pw * 10) / 10;
  const note = e.k === 'fm'
    ? `${e.note} Agora: lsu_fm_shift = ${fmtSigned(o.a)}${o.p || o.r ? ' (com altura e inclinação, não equivale só ao parâmetro)' : ''}.`
    : e.note;
  const zeroAllDisabled = !ELEMENT_KEYS.some(dirty) && !state.pw;

  return (
    <aside>
      <section>
        <h2>Peça</h2>
        <div className="chips" id="chips">
          {ELEMENT_KEYS.map((k) => (
            <button key={k} type="button" data-k={k}
              aria-pressed={sel === k}
              {...(dirty(k) ? { 'data-dirty': '' } : {})}
              onClick={(ev) => { onSelect(k); ev.currentTarget.blur(); }}>
              {BYK[k].n}
            </button>
          ))}
        </div>
        <button type="button" className="lockbtn" aria-pressed={state.lock} onClick={onToggleLock}
          title="Com a trava ligada, as lentes seguem as distâncias nominais ao longo do caminho (só altura/inclinação ajustam). Desligar libera a posição ao longo do feixe.">
          Trava das lentes: {state.lock ? 'ligada' : 'desligada'}
        </button>
        <div id="ctls">
          {CT.map(({ k, label, hint, min, max, step }) => (
            <SliderCtl
              key={k}
              id={`r_${k}`}
              label={k === 'r' ? e.ang : label!}
              hint={hint}
              value={o[k]}
              min={min} max={max} step={step}
              bipolar
              onPush={onPush}
              onInput={(v) => onOffset(sel, k, v)}
              onZero={() => { onPush(); onOffset(sel, k, 0); }}
            />
          ))}
        </div>
        <p className="note" id="enote">{note}</p>
        <div className="btns">
          <button id="zel" type="button" disabled={!(o.a || o.p || o.r)} onClick={onZeroPiece}>Zerar peça</button>
          <button id="zall" type="button" disabled={zeroAllDisabled} onClick={onZeroAll}>Zerar tudo</button>
        </div>
      </section>

      <section>
        <h2>Cenários</h2>
        <div className="scen" role="group" aria-label="Cenário de potência nas lentes">
          <button id="p780" type="button" aria-pressed={pwOn === 0} title="Volta ao original: zera os ajustes das peças e a potência extra" onClick={onScenario780}>780 nm original</button>
          <button id="p405" type="button" aria-pressed={pwOn === 4} title="Soma ~4% de potência nas lentes para compensar a absorção do plástico" onClick={onScenario405}>405 nm sem ajuste</button>
        </div>
        <p className="note">O 405 nm soma ~4% de potência nas lentes de plástico; o 780 nm volta ao original e zera os ajustes.</p>
        <div className="ctl">
          <div className="head">
            <label htmlFor="pwn">Potência a mais, %<small>405 nm em plástico: ~3–5%</small></label>
            <NumField id="pwn" value={state.pw} min={0} max={20} step={0.1} ariaLabel="Potência a mais nas lentes, %"
              onCommit={(v) => { onPush(); onPw(v); }} />
            <button type="button" className={`zero${!state.pw ? ' off' : ''}`} id="pwz" title="Zerar este parâmetro" aria-label="Zerar potência a mais nas lentes" onClick={onPwZero}>×</button>
          </div>
          <span className="swrap">
            <input type="range" id="pw" min={0} max={20} step={0.1} value={state.pw} aria-label="Potência a mais nas lentes, %"
              onPointerDown={onPush}
              onInput={(ev) => onPw(+(ev.target as HTMLInputElement).value)} />
          </span>
        </div>
      </section>

      <section>
        <h2>Ajustes automáticos</h2>
        <div className="solvers">
          <button id="sfm" type="button" className="pri" onClick={onSolveFm}><span>Focar com o espelho final</span><small>leva o foco em X para a placa</small></button>
          <button id="sl2" type="button" onClick={onSolveL2}><span>Tirar astigmatismo com a lente 2</span><small>junta os focos X e Y</small></button>
        </div>
        {solverMsg?.text ? <p className={`note ${solverMsg.kind}`} id="smsg" aria-live="polite">{solverMsg.text}</p> : null}
      </section>

      <details>
        <summary>Premissas do modelo</summary>
        <p className="note">Óptica de primeira ordem, sem a receita das lentes. A lente 1 é tratada como lente fina com potência só na varredura (X) e a lente 2 com potência só no avanço (Y). As duas foram calibradas para que a posição de referência foque a 18,2 mm da boca. Os espelhos são exatos. O polígono é o objeto da lente 2 em Y, o que corrige o tremor entre faces. Inclinar uma lente muda a potência pelas fórmulas de lente fina inclinada. Curvatura da linha, linearidade f-θ ponto a ponto e descentragem em X ficam fora, porque dependem do desenho 3D das lentes. Geometria do manual, com ±15%.</p>
        <SliderCtl id="d0" label="Ponto no foco (diâmetro), µm" value={state.d0} min={10} max={200} step={1} bipolar={false}
          onPush={onPush} onInput={(v) => onPremissa('d0', v)} />
        <SliderCtl id="m2" label="Qualidade do feixe M²" value={state.m2} min={1} max={20} step={0.1} bipolar={false}
          onPush={onPush} onInput={(v) => onPremissa('m2', v)} />
        <SliderCtl id="wb" label="Tremor das faces, ± segundos de arco" value={state.wb} min={0} max={300} step={1} bipolar={false}
          onPush={onPush} onInput={(v) => onPremissa('wb', v)} />
        <div className="btns"><button id="pdef" type="button" onClick={onPremissaReset}>Restaurar padrão</button></div>
      </details>
    </aside>
  );
}
