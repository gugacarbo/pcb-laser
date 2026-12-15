---
status: draft
date: 2026-12-04
builds-on: []
implemented-by: []
---

# Medidor de foco é uma peça imprimível validada

## Goal
Levar o medidor de foco (`cad/parts/focus_pointer.py`, hoje um esboço) a uma peça imprimível, com dois ponteiros 650 nm a ±45° que convergem no plano focal sobre a placa.

## Flow
1. Fechar a geometria do bloco, berços Ø9, pivôs e parafusos de ajuste M3.
2. Marcar as peças impressas com `*_print` para entrar na checagem de paredes.
3. Conferir, em `checks.py`, que os feixes convergem no topo da placa no foco.

## Contract
- Peças impressas do medidor com sufixo `_print`, montadas por `gen_mvp.py`.
- `check_focus_ptr` reprova se os feixes não se cruzam no plano focal (tolerância 0,025 mm).

## Edge cases

| # | WHEN ⟨trigger⟩ | THE SYSTEM SHALL ⟨response⟩ |
|---|---|---|
| 1 | WHEN os feixes não convergem no plano focal | THE SYSTEM SHALL reprovar `make check` |
| 2 | WHEN uma parede do bloco fica abaixo de 0,8 mm | THE SYSTEM SHALL reprovar `make check-tudo` |
| 3 | WHEN o bloco colide com a chapa, a LSU ou a mesa em todo o curso | THE SYSTEM SHALL reprovar `make check` |

## Out of scope
- Eletrônica e alimentação dos módulos laser.

## Open questions
- [ ] Depende das cotas reais da LSU (SPEC-0001) para a folga sob a chapa.

## Definition of Done

```bash
make check          # RESULTADO: OK — casos 1, 3
make check-tudo     # RESULTADO: OK — caso 2
make peca P=focus_pointer   # 0 inválida(s)
```

## Human review
- Imprimir e calibrar com a escala de exposição.

## Verification

```text
(fill in on close)
```
