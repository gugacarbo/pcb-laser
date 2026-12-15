---
status: accepted
date: 2026-12-07
builds-on: []
implemented-by: []
---

# Pés impressos encaixam no rasgo inferior dos perfis 2020

## Goal

Apoiar a máquina em quatro pés impressos removíveis, encaixados nas longarinas, conforme o pedido do proprietário.

## Flow

1. Gerar o pé isolado para impressão e os quatro exemplares na montagem.
2. Inserir a lingueta de cada pé pela extremidade da longarina, deslizando-a pelo rasgo inferior.
3. Posicionar os pés próximos aos cantos, sem interferir com as cabeceiras ou fixadores.

## Contract

- O encaixe acompanha o perfil 2020 B-type modelado em `cad/parts/profiles.py`: abertura nominal 6,2 mm, cavidade 11 mm e profundidade 6,1 mm.
- Cada pé é um único sólido imprimível, com sola plana; o dimensionamento deve prever folga ajustável para impressão e encaixe.
- A montagem apresenta quatro pés e substitui as quatro pastilhas sob as longarinas. A opção existente `feet=True`, relativa aos pés integrados às cabeceiras, permanece fora desta mudança.
- As dimensões do perfil e o ajuste de impressão são nominais, sujeitos a verificação física antes da fabricação definitiva.

## Edge cases

| # | WHEN ⟨trigger⟩ | THE SYSTEM SHALL ⟨response⟩ |
|---|---|---|
| 1 | WHEN o pé é gerado isoladamente | THE SYSTEM SHALL produzir um único sólido válido com sola plana e dimensões compatíveis com o volume de impressão |
| 2 | WHEN os quatro pés são posicionados | THE SYSTEM SHALL manter os pés sem interseção volumétrica com as longarinas e outras peças |
| 3 | WHEN a lingueta é inserida pela extremidade | THE SYSTEM SHALL manter sua seção dentro do espaço nominal do rasgo ao longo do deslocamento de inserção |

## Out of scope

- Pés integrados às cabeceiras: acompanhados pela SPEC-0003.
- Validação física de resistência, encaixe e antiderrapância: depende de impressão e ensaio do proprietário.

## Open questions

Nenhuma. O proprietário aceitou a direção proposta e pediu pouca folga; a altura e a trava foram alteradas pela SPEC-0007; conferir a retenção na peça física.

## Definition of Done

A implementação deve acrescentar verificações executáveis para os casos 1–3 e integrá-las aos comandos existentes:

```bash
make peca P=pe_perfil       # 0 inválida(s), um sólido imprimível — caso 1
make check                  # RESULTADO: OK, incluindo as verificações de encaixe e colisões — casos 2 e 3
python3 scripts/docs-check  # saída 0
```

## Human review

- Conferir a forma, estabilidade, método de fixação, montagem e ajuste no perfil real.

## Verification

```text
(fill in on close)
```
