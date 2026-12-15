---
status: accepted
date: 2026-12-07
builds-on: []
implemented-by: []
---

# Furo passante M3 e rebaixo nos pés dos perfis

## Goal

Permitir inserir por baixo de cada pé um parafuso M3 e sua arruela, deixando a cabeça dentro da sola.

## Flow

1. Gerar os pés isolados e os quatro pés da montagem.
2. Inserir o parafuso e a arruela pelo rebaixo na sola.

## Contract

- Cada pé tem um furo vertical passante central de diâmetro nominal 3,4 mm.
- O rebaixo cilíndrico é aberto na sola, com diâmetro nominal 7,5 mm e profundidade 4,7 mm, acomodando cabeça cilíndrica DIN 912 M3 e arruela lisa DIN 125 M3 modeladas em `cad/parts/fasteners.py`.
- As cotas são nominais para impressão e devem ser conferidas fisicamente. Não se modela rosca ou elemento de fixação no perfil nesta mudança.
- Permanecem os quatro pés e o encaixe por deslizamento da SPEC-0004.

## Edge cases

| # | WHEN ⟨trigger⟩ | THE SYSTEM SHALL ⟨response⟩ |
|---|---|---|
| 1 | WHEN um pé é gerado | THE SYSTEM SHALL produzir um sólido válido com furo passante central e rebaixo aberto na sola |
| 2 | WHEN a cabeça e a arruela nominais são posicionadas no rebaixo | THE SYSTEM SHALL acomodá-las sem interseção com o pé e sem ultrapassarem a sola |
| 3 | WHEN o pé é montado no perfil | THE SYSTEM SHALL preservar a inserção e a ausência de interferência da SPEC-0004 |

## Out of scope

- Rosquear, furar ou modificar o perfil; porcas, comprimento do parafuso e comprovação de fixação não estão definidos e dependem do destino da haste.
- Verificação física de resistência e montagem, dependente de impressão e ensaio.

## Open questions

Nenhuma para o furo no pé; o destino da haste está fora do escopo.

## Definition of Done

As verificações novas devem ser incorporadas ao teste `cad/tests/pe_perfil.py`, executado por `make check`:

```bash
make peca P=pe_perfil       # 0 inválida(s), um sólido
make check                  # RESULTADO: OK, incluindo verificação do furo, do rebaixo e da inserção — casos 1–3
python3 scripts/docs-check  # saída 0
```

## Human review

- Conferir dimensões do parafuso e arruela reais e a solução de fixação.

## Verification

```text
(fill in on close)
```
