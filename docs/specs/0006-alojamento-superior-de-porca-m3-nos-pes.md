---
status: accepted
date: 2026-12-07
builds-on: []
implemented-by: []
---

# Alojamento superior de porca M3 nos pés

## Goal

Acomodar uma porca M3 na face superior de cada pé, alinhada com o furo passante existente.

## Flow

1. Inserir uma porca sextavada M3 no alojamento da face superior do pé.
2. Deslizar o pé com a porca pela extremidade do perfil e inserir o parafuso pela sola.

## Contract

- Cada pé recebe alojamento sextavado aberto na face superior, centralizado no furo, com 5,7 mm entre faces e 2,5 mm de profundidade nominal.
- As cotas acomodam a porca DIN 934 M3 modelada em `cad/parts/fasteners.py` (5,5 mm entre faces, 2,4 mm de altura); o ajuste físico depende da impressão.
- O alojamento permanece no volume do rasgo do perfil modelado; o pé continua um único sólido. Os requisitos dos furos, rebaixos inferiores e inserção das SPEC-0004 e SPEC-0005 permanecem.
- O parafuso e a porca prendem-se entre si através do pé; pressionam o perfil para travar o pé, conforme a SPEC-0007.

## Edge cases

| # | WHEN ⟨trigger⟩ | THE SYSTEM SHALL ⟨response⟩ |
|---|---|---|
| 1 | WHEN o pé é gerado | THE SYSTEM SHALL produzir um sólido válido com alojamento sextavado central e furo passante preservado |
| 2 | WHEN a porca nominal é inserida | THE SYSTEM SHALL acomodá-la sem interseção com o pé e abaixo ou ao nível da face superior |
| 3 | WHEN o pé com porca é inserido no perfil | THE SYSTEM SHALL evitar interseção com o perfil modelado ao longo da inserção |

## Out of scope

- Mudança do perfil; a fixação longitudinal é tratada na SPEC-0007.
- Validação física de impressão, resistência, ajuste e retenção.

## Open questions

Nenhuma para o alojamento proposto.

## Definition of Done

As verificações dos casos abaixo devem integrar `cad/tests/pe_perfil.py`:

```bash
make peca P=pe_perfil       # 0 inválida(s), um sólido — caso 1
make check                  # RESULTADO: OK, incluindo testes do alojamento, porca e inserção — casos 1–3
python3 scripts/docs-check  # saída 0
```

## Human review

- Conferir montagem, ajuste físico e finalidade da porca.

## Verification

```text
(fill in on close)
```
