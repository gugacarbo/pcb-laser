import { useEffect, useRef, useState } from 'react';

/**
 * Campo numérico com texto local: commitar só no blur/Enter (como o <input> original),
 * para não brigar com a digitação de valores parciais ("-", "14.", etc.).
 */
export function NumField({
  id, value, min, max, step, onCommit, ariaLabel,
}: {
  id: string;
  value: number;
  min?: number;
  max?: number;
  step?: number;
  onCommit: (v: number) => void;
  ariaLabel?: string;
}) {
  const [txt, setTxt] = useState(() => String(value));
  const focused = useRef(false);
  useEffect(() => { if (!focused.current) setTxt(String(value)); }, [value]);
  const commit = () => {
    const v = parseFloat(txt);
    if (!isNaN(v)) onCommit(v);
    else setTxt(String(value));
  };
  return (
    <input
      type="number"
      id={id}
      name={id}
      min={min}
      max={max}
      step={step}
      value={txt}
      aria-label={ariaLabel}
      inputMode="decimal"
      autoComplete="off"
      spellCheck={false}
      onFocus={(e) => { focused.current = true; e.currentTarget.select(); }}
      onBlur={() => { focused.current = false; commit(); }}
      onChange={(e) => setTxt(e.target.value)}
      onKeyDown={(e) => { if (e.key === 'Enter') (e.target as HTMLInputElement).blur(); }}
    />
  );
}
