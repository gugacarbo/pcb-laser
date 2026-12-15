---
status: accepted
date: 2026-12-07
builds-on: []
implemented-by: []
---

# Pés arredondados com borracha adesiva inferior

## Goal

Arredondar os cantos dos pés de perfil e apoiar cada um em uma borracha colada, mantendo acesso ao parafuso de trava.

## Flow

1. Imprimir os quatro pés com os cantos verticais da base arredondados.
2. Colar uma borracha de 2 mm de espessura sob cada pé, alinhando o furo central com o parafuso.
3. Apertar ou afrouxar a trava pela abertura da borracha.

## Contract

- A base nominal 20 × 20 mm de cada pé tem quatro cantos verticais com raio de 2 mm; permanecem a lingueta, a porca e a trava da SPEC-0007.
- Cada pé recebe uma peça separada de borracha adesiva de 2 mm de espessura, com contorno coincidente com a base arredondada e furo central passante de diâmetro 8 mm.
- A face superior da borracha encosta na sola do pé; não há sobreposição de volume entre as peças. A face inferior fica 2 mm abaixo da sola impressa. A espessura da cola não é modelada.
- As quatro borrachas constam na montagem e na lista de materiais como borracha adesiva, sem tratá-las como material de impressão.
- A abertura permanece livre para acessar o parafuso e sua arruela. Resistência da colagem, aderência na bancada e comportamento sob carga dependem de ensaio físico.

## Edge cases

| # | WHEN ⟨trigger⟩ | THE SYSTEM SHALL ⟨response⟩ |
|---|---|---|
| 1 | WHEN o pé é gerado | THE SYSTEM SHALL produzir um sólido válido com quatro cantos arredondados e manter a funcionalidade da trava |
| 2 | WHEN a montagem é gerada | THE SYSTEM SHALL apresentar quatro borrachas de 2 mm encostadas nos pés, sem sobreposição de volume com os pés ou com outras peças |
| 3 | WHEN o parafuso de trava é acessado por baixo | THE SYSTEM SHALL manter uma passagem central de 8 mm através da borracha |
| 4 | WHEN a lista de materiais é gerada | THE SYSTEM SHALL registrar quatro pés impressos e quatro borrachas adesivas separadamente |

## Out of scope

- Projeto de cola, tipo específico de borracha e validação física de aderência, resistência, nivelamento ou vibração.
- Alterações na geometria dos pés integrados às cabeceiras (`feet=True`), acompanhados pela SPEC-0003.

## Open questions

Nenhuma para o modelo nominal proposto. O raio de 2 mm interpreta o pedido de arredondar um pouco e pode ser ajustado após revisão.

## Definition of Done

As verificações novas devem ser acrescentadas a `cad/tests/pe_perfil.py` e executadas por `make check`:

```bash
make peca P=pe_perfil        # 0 inválida(s), sólido válido — caso 1
make check                   # RESULTADO: OK, com testes dos casos 1–4
make check-tudo              # RESULTADO: OK, incluindo paredes — caso 1
python3 scripts/docs-check   # saída 0
```

## Human review

- Conferir a aparência, a escolha da borracha e a adesão no protótipo físico.

## Verification

```text
(fill in on close)
```
