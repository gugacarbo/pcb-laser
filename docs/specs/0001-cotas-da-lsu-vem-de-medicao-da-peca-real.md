---
status: draft
date: 2026-12-04
builds-on: []
implemented-by: []
---

# Cotas da LSU vêm de medição da peça real

## Goal
Trocar as cotas estimadas pelo manual (±15%) da LSU Brother LU7176001 (`BR` e `PROFILE` em `cad/parts/lsu_brother.py`) por medidas da peça real, para que o berço, a chapa e o plano focal fiquem confiáveis para impressão.

## Flow
1. Medir a LSU real (paquímetro): caixa, pés de fixação, furos, janela de saída e altura da janela ao fundo.
2. Registrar as medidas, com a data e a incerteza, num comentário junto de `BR`/`PROFILE`.
3. Regenerar o modelo e conferir colisões e o foco.

## Contract
- `BR` e `PROFILE` trazem só valores medidos (ou marcados explicitamente como estimados).
- `z_focus`/`z_exit` em `derivadas()` continuam derivados dessas cotas.

## Edge cases

| # | WHEN ⟨trigger⟩ | THE SYSTEM SHALL ⟨response⟩ |
|---|---|---|
| 1 | WHEN a cota medida diverge mais de 1 mm da estimada | THE SYSTEM SHALL ser regenerado e reverificado (colisão e foco) antes do aceite |
| 2 | WHEN a mudança gera colisão entre LSU e berço/chapa | THE SYSTEM SHALL reprovar em `make check` |

## Out of scope
- Redesenho do berço além do necessário para acomodar as cotas reais.

## Open questions
- [ ] Medidas da peça real (dependem de acesso físico à LSU).
- [ ] Distância focal real a partir da janela (hoje ~18 mm pelo manual).

## Definition of Done

```bash
make check          # RESULTADO: OK — casos 1, 2
make check-tudo     # RESULTADO: OK (paredes) após regenerar o berço
```

## Human review
- Conferir as medidas contra a peça; a verificação do agente só garante coerência do modelo.

## Verification

```text
(fill in on close)
```
