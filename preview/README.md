# Percurso do laser na LSU — preview (React + TypeScript + Bun)

Simulador interativo do caminho óptico da LSU Brother LU7176001 (corte lateral),
reescrito a partir de `build/percurso-laser.html` (que continua lá para comparação).

## Rodar

```bash
bun install
bun run dev        # http://localhost:5173
bun run build      # tsc --noEmit + vite build -> dist/
```

## Estrutura

- `src/optics.ts` — núcleo óptico puro (sem DOM): geometria das peças, traçado do
  feixe, focos X/Y, ponto, tremor entre faces, escala, colisão com a carcaça.
  A placa é assentada automaticamente no foco mais baixo; o traçado não depende dela.
- `src/state.ts` — carga de estado (localStorage `lsu-optica-v1`, mesmo formato do
  HTML legado) + query params; salvamento e sincronização da URL.
- `src/App.tsx` — palco SVG, arrastar/zoom/teclas, toolbar (incl. rotação do conjunto).
- `src/components/Panel.tsx` — painel lateral: peça selecionada, cenários, solvers, premissas.
- `src/components/ResultsCard.tsx` — card colapsável “Na placa” + inset do ponto.

## Query params

Mesmos do preview em HTML: `lock=0`, `<peça>_a/_p/_r` (peça = `poly|l1|bm|l2|fm`),
`pw`, `d0`, `m2`, `wb`, `rot`, `sel`, `dist_d1/dist_d12/dist_d2f`.
Ex.: `?lock=0&poly_a=5&l1_a=14.75&bm_a=40&bm_r=4&l2_a=-45.5&l2_p=3&l2_r=4&fm_a=-1.25&fm_p=-1.51&fm_r=4&pw=1`
