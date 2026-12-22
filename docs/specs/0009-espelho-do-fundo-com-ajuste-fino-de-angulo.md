---
status: draft
date: 2026-12-21
builds-on: []
implemented-by: []
---

# Espelho do fundo com ajuste fino de ângulo

## Goal

Alinhar o feixe com o centro da lente 2 girando o espelho do fundo por um parafuso, sem depender da precisão angular da impressão 3D.

## Flow

1. Colar as esferas: duas no suporte e uma na base. Instalar os três insertos M3 × 4.
2. Colar o espelho nos três ressaltos do suporte, com a face refletora para o feixe.
3. Entrar com o suporte por trás da base, até as esferas do alto assentarem no cone e no V, e prendê-lo com os dois M3 com mola.
4. Girar o parafuso de ajuste até o feixe passar pelo centro da lente 2 e travar com a contraporca.

## Contract

- O suporte (`LSU_MirrorMount_Carrier_print`) apoia na base só pelas três esferas de aço Ø6. As duas do alto definem o eixo de giro, paralelo a X.
- A alavanca entre o eixo e o parafuso é de 41 mm: uma volta do M3 gira o espelho cerca de 0,70°, e 1/12 de volta move o feixe cerca de 0,1 mm na lente 2.
- O curso é de ±2° sem o suporte ou o espelho tocarem na base.
- A face refletora do espelho do fundo, e não o meio do vidro, passa pelo ponto óptico `back_mirror`.
- As ferragens constam na montagem e na lista de materiais.

## Edge cases

| # | WHEN ⟨trigger⟩ | THE SYSTEM SHALL ⟨response⟩ |
|---|---|---|
| 1 | WHEN o suporte está na posição nominal | THE SYSTEM SHALL encostar nas três esferas sem sobreposição de volume com a base |
| 2 | WHEN o ajuste vai a qualquer ponto de ±2° | THE SYSTEM SHALL manter pelo menos 0,3 mm entre as peças que giram e a base |
| 3 | WHEN o conjunto é retirado para trás | THE SYSTEM SHALL sair sem bater na base |
| 4 | WHEN os feixes são traçados na posição nominal | THE SYSTEM SHALL deixá-los livres da base e do suporte |
| 5 | WHEN a base e o suporte são gerados | THE SYSTEM SHALL produzir sólidos únicos, válidos e sem parede abaixo de 0,8 mm |

## Out of scope

- Ajuste do espelho final e das lentes; suporte do motor do polígono e do laser (SPEC-0011).
- Fixação da base óptica na chapa do berço.

## Open questions

- [ ] Dimensões reais do espelho do fundo da LSU doadora (modelo: 74 × 8 × 2 mm, estimado). Ver SPEC-0001.

## Definition of Done

```bash
uv run python cad/b123d/testar_espelho.py   # RESULTADO: OK — casos 1 a 5 (sólidos)
make check                                  # RESULTADO: OK, com o teste acima
make check-tudo                             # RESULTADO: OK — caso 5 (paredes)
```

## Human review

- Conferir no protótipo a estabilidade do ajuste depois de travar e com a máquina vibrando.

## Verification

```text
(fill in on close)
```
