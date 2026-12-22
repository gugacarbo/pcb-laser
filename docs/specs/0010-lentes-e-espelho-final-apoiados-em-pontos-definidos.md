---
status: draft
date: 2026-12-21
builds-on: []
implemented-by: []
---

# Lentes e espelho final apoiados em pontos definidos

## Goal

Fazer cada lente voltar sempre à mesma posição, sem folga e sem ser torcida, e permitir nivelar a lente 2 por calço, sem mecanismo de regulagem próprio.

## Flow

1. Instalar quatro insertos M3 × 4 nos canais das garras.
2. Pôr um calço de 0,3 mm sobre o filete de cada ponta da lente 2.
3. Descer as lentes nos rasgos, montar as garras e os M3 × 16 com arruela e mola, e apertar até a mola ficar com 6 mm.
4. Colar o espelho final nos três ressaltos, com a face refletora para o feixe.
5. Acertar o laser (centro da lente 1) e o espelho do fundo (centro da lente 2, SPEC-0009). Se a linha sair torta, trocar o calço de uma das pontas da lente 2.

## Contract

- Na espessura, cada lente encosta em três ressaltos: dois na ponta −X e um na ponta +X. Na altura, em um filete por ponta.
- As garras (`LSU_LensClamp_*_print`) são rígidas; a força vem da mola de aço. A face a 45° empurra a lente para baixo e contra os ressaltos.
- O calço nominal da lente 2 (`LSU_LensShim_0p3`) já está na conta: um mais fino desce aquela ponta e um mais grosso sobe.
- O espelho final encosta na base só por três ressaltos de cola, além do apoio de baixo nas pontas.
- Espessura e altura das ópticas são parâmetros (`lens1_th`, `lens2_th`, `final_mirror_th` em `lsu_brother.py`).
- As ferragens constam na montagem e na lista de materiais.

## Edge cases

| # | WHEN ⟨trigger⟩ | THE SYSTEM SHALL ⟨response⟩ |
|---|---|---|
| 1 | WHEN as lentes estão montadas | THE SYSTEM SHALL encostar cada uma em todos os ressaltos, filetes ou calços e nas duas garras, sem sobreposição de volume |
| 2 | WHEN as garras são retiradas | THE SYSTEM SHALL deixar a lente sair pelo rasgo sem bater na base |
| 3 | WHEN o espelho final é retirado para cima | THE SYSTEM SHALL sair sem bater na base nem nas garras |
| 4 | WHEN os feixes são traçados | THE SYSTEM SHALL deixá-los livres da base, das garras e das ferragens |
| 5 | WHEN a base e as garras são geradas | THE SYSTEM SHALL produzir sólidos únicos, válidos, com malha fechada e sem parede abaixo de 0,8 mm |

## Out of scope

- Batente em X: resta 0,25 mm de folga por ponta, corrigível por software.
- Ajuste do laser (SPEC-0011); fixação da base na chapa do berço.

## Open questions

- [ ] Espessura, altura e formato das pontas das lentes reais; os apoios supõem pontas retangulares. Ver SPEC-0001.

## Definition of Done

```bash
uv run python cad/b123d/testar_apoios.py    # RESULTADO: OK — casos 1 a 5 (sólidos)
make check                                  # RESULTADO: OK, com o teste acima
make check-tudo                             # RESULTADO: OK — caso 5 (paredes)
```

## Human review

- Conferir no protótipo se o aperto das garras marca ou empena as lentes.

## Verification

```text
(fill in on close)
```
