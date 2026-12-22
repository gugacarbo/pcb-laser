---
status: draft
date: 2026-12-22
builds-on: []
implemented-by: []
---

# Motor do polígono e laser apoiados na base óptica

## Goal

Prender o motor do polígono e o laser de 405 nm na mesma base das lentes e espelhos, com regulagem de altura e inclinação, sem impedir a retirada das ópticas.

## Flow

1. Instalar os insertos M3 × 4: sete na base, quatro na placa do motor e dois no carro do laser.
2. Montar as lentes e o espelho final (SPEC-0010), antes da placa do motor e do carro.
3. Parafusar o motor na placa e a placa nos quatro assentos da base.
4. Pôr a fenda no rasgo do carro, deitar o módulo no V e prender com a chapa de alumínio. Montar o carro sobre as três molas.
5. Colimar pela célula da lente, girar o módulo no V para alinhar o feixe e acertar altura e inclinação nos três parafusos de mira.

## Contract

- O laser fica do lado +X e aponta em −X direto para a face do polígono, sem espelho intermediário.
- A placa do motor (`LSU_RotorMount_Plate_print`) assenta em quatro pontos da base: duas colunas na barra da frente e dois ressaltos nas paredes inclinadas. Calços nesses pontos acertam a altura do polígono.
- O carro do laser (`LSU_LaserMount_Carriage_print`) assenta em três molas; uma volta de um parafuso (0,5 mm) inclina o feixe cerca de 1,1° na direção do polígono.
- A placa e o carro saem por cima, sem desmontar as ópticas.
- Furação do motor, módulo do laser e posições são parâmetros (`RL` em `rotor_laser.py`, `LD` em `ld405.py`).

## Edge cases

| # | WHEN ⟨trigger⟩ | THE SYSTEM SHALL ⟨response⟩ |
|---|---|---|
| 1 | WHEN o conjunto está montado | THE SYSTEM SHALL encostar a placa nos quatro assentos, o motor na placa e o módulo no V e na chapa, sem sobreposição de volume |
| 2 | WHEN os feixes são traçados | THE SYSTEM SHALL deixá-los livres da base e das peças novas |
| 3 | WHEN o carro sobe ou desce 1 mm ou inclina 1° | THE SYSTEM SHALL não bater em nenhuma peça parada |
| 4 | WHEN uma chave reta desce sobre os parafusos de mira, da placa e das garras | THE SYSTEM SHALL chegar à cabeça sem obstáculo |
| 5 | WHEN a placa e o carro estão retirados | THE SYSTEM SHALL deixar as lentes e o espelho final saírem para cima |
| 6 | WHEN a base, a placa e o carro são gerados | THE SYSTEM SHALL produzir sólidos únicos, válidos, com malha fechada e sem parede abaixo de 0,8 mm |

## Out of scope

- Placa do driver do laser, sensor de início de linha e carenagem.
- Fixação da base na chapa do berço.

## Open questions

- [ ] Furação, contorno e altura real do motor; o modelo supõe quatro furos em (±30; −17) e (±30; 21).
- [ ] Diâmetro e comprimento do módulo do laser; o modelo supõe Ø12 × 30.
- [ ] Existe lente cilíndrica entre o laser original e o polígono? Há 13,5 mm livres entre a placa do motor e o carro.
- [ ] Temperatura do módulo em uso contínuo e necessidade de imprimir o carro em ASA.

## Definition of Done

```bash
uv run python cad/b123d/testar_rotor_laser.py   # RESULTADO: OK — casos 1 a 4 e 6 (sólidos)
uv run python cad/b123d/testar_apoios.py        # RESULTADO: OK — caso 5
make check                                      # RESULTADO: OK, com os testes acima
make check-tudo                                 # RESULTADO: OK — caso 6 (paredes)
```

## Human review

- Conferir no protótipo a vibração com o polígono girando e se a mira se mantém depois de aquecer.

## Verification

```text
(fill in on close)
```
