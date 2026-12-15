---
status: draft
date: 2026-12-04
builds-on: []
implemented-by: []
---

# Pés integrados às cabeceiras geram sólido válido

## Goal
Permitir `feet=True` em `cad/mvp_params.py`: hoje os pés integrados às cabeceiras provocam `Null shape` na janela do ombro (`cad/parts/cabeceira.py`), e o parâmetro precisa ficar em `False`.

## Flow
1. Reproduzir: `make peca P=cabeceira A='{"feet": True}'` (ou override equivalente em `parts(d)`).
2. Corrigir a sequência booleana/arredondamento da janela do ombro com os pés.
3. Regenerar a montagem com `feet=True` e verificar.

## Contract
- Com `feet=True`, as cabeceiras são sólidos válidos e as pastilhas de borracha não são geradas (os pés as substituem).

## Edge cases

| # | WHEN ⟨trigger⟩ | THE SYSTEM SHALL ⟨response⟩ |
|---|---|---|
| 1 | WHEN `feet=True` | THE SYSTEM SHALL gerar cabeceiras válidas, sem `Null shape` |
| 2 | WHEN `feet=False` | THE SYSTEM SHALL gerar a mesma geometria de hoje |
| 3 | WHEN os pés ficam com parede abaixo de 0,8 mm | THE SYSTEM SHALL reprovar `make check-tudo` |

## Out of scope
- Mudar o padrão para `feet=True` (decisão separada).

## Open questions
- [ ] Formato exato da chamada de override em `make peca` para a cabeceira.

## Definition of Done

```bash
make peca P=cabeceira       # 0 inválida(s) — caso 2
make check-tudo             # RESULTADO: OK — casos 1, 3 com feet=True
```

## Human review
- Avaliar a estabilidade e a aparência dos pés impressos.

## Verification

```text
(fill in on close)
```
