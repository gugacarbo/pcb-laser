# Lista de materiais — PCB Laser (v2 MVP)

> Gerado por `cad/bom.py` a partir de `cad/mvp.FCStd`. Não edite à mão:
> rode o gerador (ou o próprio `bom.py`) de novo.

## Totais de compra

Soma de cada peça em todos os usos (perfil e varão em mm, sem perda de corte).

| Categoria | Item | Total | Usos |
|---|---|---:|---|
| Perfil 2020 | Perfil 2020 B-type rasgo 6 | **496.0 mm (2 pç)** | longarina |
| Movimento linear | Rolamento linear LM8LUU (longo) | **2 un** |  |
| Movimento linear | Varão retificado Ø8 h6 | **496.0 mm (2 pç)** |  |
| Transmissão | Acoplador flexível 5x8 | **1 un** |  |
| Transmissão | Anel de trava Ø8 com parafuso (shaft collar) | **2 un** | fuso, um de cada lado do 608: segura o empuxo nos dois sentidos |
| Transmissão | Fuso trapezoidal Tr8 (passo conforme Params) | **219.5 mm (1 pç)** | ponta Ø8 lisa no mancal; normalmente vendido com a porca |
| Transmissão | Motor de passo NEMA17 | **1 un** | já disponível — sem custo |
| Transmissão | Porca T8 anti-backlash (POM, com mola) | **1 un** | no suporte com folga radial: desacopla o wobble do fuso |
| Transmissão | Rolamento 608ZZ | **1 un** | mancal do fuso na cabeceira |
| Fixação | Arruela M3 (calço de foco, sortidas) | **18 un** | ajuste de foco: calços sob as orelhas |
| Fixação | Arruela M3 DIN 125 | **31 un** | NEMA17: sob os M3 no rebaixo da cabeceira; diodo 405: carro (sob os M3 de cabeça baixa); diodo 405: pontos de mira; diodo 405: piso (em cima e embaixo); monitor fixo: sob os M3 no rebaixo do bloco; blocos LM8LUU: sob a porca, no plástico; suporte da porca T8: sob a porca, no plástico; esquadro de registro: sob a cabeça |
| Fixação | Arruela M5 DIN 125 | **16 un** | cabeceiras e pilares: sob os M5, no plástico |
| Fixação | Inserto roscado M3 (heat-set) | **12 un** | colunas da LSU (6 no topo, 6 na base) |
| Fixação | Inserto roscado M3 x 5,7 (heat-set, furo Ø4,0) | **3 un** | diodo 405: pedestal |
| Fixação | Inserto roscado M5 (heat-set) | **8 un** | topo dos pilares |
| Fixação | Mola de compressão Ø5 x 8 (fio 0,5) | **3 un** | diodo 405: entre o carro e o pedestal (bolso de 3 mm) |
| Fixação | Parafuso M2x4 DIN 912 | **2 un** | diodo 405: fenda -> sela |
| Fixação | Parafuso M2x6 DIN 912 | **6 un** | diodo 405: placa do driver -> bossas (rosqueia no plástico, furo Ø1,7); monitor fixo: placa do TIA -> bloco (rosqueia no plástico, furo Ø1,7) |
| Fixação | Parafuso M3x10 DIN 912 | **16 un** | diodo 405: pedestal -> piso da LSU (furar Ø3,4); esquadro de registro -> mesa (macho M3); colunas da LSU -> chapa (por baixo); orelhas da LSU -> colunas (no lugar dos Taptite M3x6) |
| Fixação | Parafuso M3x12 DIN 912 | **8 un** | blocos LM8LUU -> mesa |
| Fixação | Parafuso M3x16 DIN 912 | **11 un** | NEMA17 -> cabeceira de trás (por dentro, no rebaixo); diodo 405: 3 pontos de mira (carro -> pedestal); porca T8 -> suporte |
| Fixação | Parafuso M3x8 DIN 7984 (cabeça baixa) | **2 un** | diodo 405: carro -> sela, por baixo |
| Fixação | Parafuso M3x8 DIN 912 | **6 un** | monitor fixo: bloco -> chapa do berço (rosca M3 na chapa); micro chave -> cabeceira |
| Fixação | Parafuso M5x10 DIN 912 | **8 un** | chapa do berço -> pilares |
| Fixação | Parafuso M5x12 DIN 912 | **16 un** | cabeceiras e pilares -> longarinas |
| Fixação | Parafuso sem cabeça M3x4 com ponta de nylon | **1 un** | diodo 405: trava o módulo na sela (deixa girar) |
| Fixação | Passa-fio de borracha p/ furo Ø6 | **1 un** | diodo 405: cabo do driver na parede +X da LSU (furar Ø6) |
| Fixação | Porca M3 | **12 un** | blocos LM8LUU -> mesa; porca T8 -> suporte |
| Fixação | Porca M3 fina DIN 439 | **2 un** | diodo 405: sob o piso da LSU (pouca folga até a chapa do berço) |
| Fixação | Porca T M5 rasgo 6 | **16 un** | cabeceiras e pilares -> longarinas |
| Fixação | Pé adesivo de borracha Ø12×2 (tipo Bumpon) | **8 un** | sob os pés das cabeceiras, 2 por canto |
| Chapas / usinados | Chapa do berço da LSU | **1 un** | alumínio 3 mm; rasgo do feixe (largura útil + 20) × 10; abaixo da LSU, acima da placa |
| Chapas / usinados | Fenda do diodo 405 (trocável) | **1 un** | chapa 0,5 mm (latão/alumínio/lâmina); fenda 1 × 5 mm; fazer várias larguras |
| Chapas / usinados | Mesa | **1 un** | alumínio ou MDF, 8 furos M3 |
| Chapas / usinados | Sela/dissipador do diodo 405 | **1 un** | alumínio 6061; furo Ø12 H7 passante; roscas M3 (lado, sem-cabeça), 2× M3 x 7 embaixo, 2× M2 x 5 na frente; chanfros 0,5 |
| Impresso 3D | Bloco do LM8LUU | **2 un** | PETG, 2× M3 na mesa |
| Impresso 3D | Bloco do monitor de potência fixo (BPW34 + TIA) | **1 un** | sob a chapa do berço, ponta +X da varredura; PETG preto |
| Impresso 3D | Cabeceira da frente (varões + 608 + fim de curso) | **1 un** | PETG, 20% gyroid; prende as longarinas |
| Impresso 3D | Cabeceira de trás (varões + motor) | **1 un** | PETG, 20% gyroid; prende as longarinas |
| Impresso 3D | Carro de mira do diodo 405 | **1 un** | PETG 100% na região dos furos; nervura sob o balanço; 3 furos de ajuste + 2 M3 baixos para a sela |
| Impresso 3D | Coluna da orelha da LSU (topo a 5°) | **6 un** | PETG 40%; 3 alturas (frente/meio/trás), 2 de cada; inserto M3 em cima e embaixo |
| Impresso 3D | Esquadro de registro da placa (canto frente-esquerda) | **1 un** | 1,4 mm de altura: abaixo da superfície da placa |
| Impresso 3D | Pedestal do diodo 405 + plataforma do driver | **1 un** | PETG; base segue o piso da LSU; 3 bolsos de mola com inserto M3; 2 oblongos p/ o piso; 4 bossas da placa |
| Impresso 3D | Pilar do berço da LSU | **4 un** | PETG, 4 perímetros, 40% gyroid; 2× M5 no rasgo de fora da longarina, 2 insertos M5 no topo |
| Impresso 3D | Suporte da porca T8 | **1 un** |  |
| Outros | Amp. op. MCP6022 (DIP-8, 10 MHz, rail-to-rail) | **1 un** | monitor fixo: transimpedância + filtro/buffer |
| Outros | Cabo 4 vias blindado ~0,2 mm² (alimentação, GND, EN, MOD) | **1 un** | diodo 405: driver -> eletrônica principal, malha no GND do driver; comprimento conforme montagem |
| Outros | Cabo blindado 3 vias ~0,2 mm², ~0,6 m | **1 un** | monitor de potência: placa do TIA -> Pico (3V3, GND, saída -> ADC) |
| Outros | Carcaça de módulo laser Ø12 x 30 p/ diodo 5,6 mm, com célula M9 x 0,5 e lente de vidro 405 nm | **1 un** | comprar sem diodo; latão/cobre; a célula rosqueada é o ajuste de colimação |
| Outros | Componentes do driver 405 (MOSFET DPAK, amp. op. SOIC-8, shunt 2512, eletrolítico, trimpot 3296W) | **1 un** | indicativos: definir no esquemático |
| Outros | Conector JST-PH 2 vias vertical (base + plugue) | **1 un** | diodo -> driver |
| Outros | Conector JST-XH 4 vias entrada lateral (S4B-XH-A + plugue) | **1 un** | entrada do driver |
| Outros | Difusor de PTFE 6 × 6 × 1 mm | **1 un** | monitor fixo; alternativa: 2–4 folhas de papel sulfite |
| Outros | Diodo laser 405 nm TO-18 Ø5,6 (substitui o de 780 nm) | **1 un** | já disponível; prensado no módulo Ø12; operar a ~80–100 mW; ESD: pinos em curto até soldar |
| Outros | Fio de silicone 26 AWG, vermelho e preto | **1 un** | diodo 405: ~15 cm de cada (pinos -> J1) |
| Outros | Fotodiodo BPW34 (DIP, Vishay) | **1 un** | monitor de potência fixo |
| Outros | Micro chave fim de curso com alavanca (KW12) | **1 un** |  |
| Outros | Pasta térmica (não condutiva) | **1 un** | diodo 405: módulo -> sela |
| Outros | Placa do driver do laser 405 (projeto próprio) | **1 un** | corrente constante + modulação rápida; 4 furos Ø2,4; esquemático a definir (seção 5) |
| Outros | Placa perfurada 17 × 17 mm (TIA do monitor) | **1 un** | cortar de uma placa padrão 2,54 mm |
| Outros | Resistores e capacitores 0805/PTH sortidos (TIA) | **1 un** | monitor de potência: Rf 10–47 kΩ, Cf 10–100 pF, filtro RC, desacoplamento 100 nF |
| Outros | Terminais crimpáveis JST-PH e JST-XH | **1 un** | kit; 2 PH + 4 XH |
| Outros | Termo-retrátil Ø1,5 (2:1) | **2 un** | diodo 405: emendas dos pinos, ~6 mm cada |
| Outros | Unidade laser Brother LU7176001 (MFC-8890DW / HL-5340D) | **1 un** | doadora |

## Filamento das peças impressas (estimativa)

PETG 1.75 mm, 1.27 g/cm³; casca 1.2 mm (perímetros + topo/fundo), preenchimento 30% (40% em torres e esquadros, 20% nas cabeceiras). Calculado do sólido do CAD: erro típico ±15%; o valor exato sai do fatiador.

| Peça | Qtd | g (total) | m (total) |
|---|---:|---:|---:|
| Pilar do berço da LSU | 4 | 83 | 27.2 |
| Cabeceira de trás (varões + motor) | 1 | 64 | 20.9 |
| Cabeceira da frente (varões + 608 + fim de curso) | 1 | 63 | 20.6 |
| Bloco do LM8LUU | 2 | 29 | 9.6 |
| Pedestal do diodo 405 + plataforma do driver | 1 | 24 | 7.9 |
| Coluna da orelha da LSU (topo a 5°) | 6 | 22 | 7.1 |
| Suporte da porca T8 | 1 | 12 | 4.0 |
| Carro de mira do diodo 405 | 1 | 9 | 2.8 |
| Bloco do monitor de potência fixo (BPW34 + TIA) | 1 | 5 | 1.7 |
| Esquadro de registro da placa (canto frente-esquerda) | 1 | 1 | 0.3 |
| **Total** | | **312** | **102.1** |
| Com 10% de perda (suporte, purga, teste) | | **343** | **112.3** |

# Detalhe por uso

## Perfil 2020

| Item | Medida | Qtd | Obs |
|---|---|---:|---|
| Perfil 2020 B-type rasgo 6 — longarina | 248.0 mm | 2 | corte reto |

## Movimento linear

| Item | Medida | Qtd | Obs |
|---|---|---:|---|
| Rolamento linear LM8LUU (longo) | Ø8×Ø15×45 | 2 |  |
| Varão retificado Ø8 h6 | 248 mm | 2 |  |

## Transmissão

| Item | Medida | Qtd | Obs |
|---|---|---:|---|
| Acoplador flexível 5x8 | Ø19x25 | 1 |  |
| Anel de trava Ø8 com parafuso (shaft collar) |  | 2 | fuso, um de cada lado do 608: segura o empuxo nos dois sentidos |
| Fuso trapezoidal Tr8 (passo conforme Params) | 220 mm | 1 | ponta Ø8 lisa no mancal; normalmente vendido com a porca |
| Motor de passo NEMA17 | corpo 40 mm | 1 | já disponível — sem custo |
| Porca T8 anti-backlash (POM, com mola) |  | 1 | no suporte com folga radial: desacopla o wobble do fuso |
| Rolamento 608ZZ | 8×22×7 | 1 | mancal do fuso na cabeceira |

## Fixação

| Item | Medida | Qtd | Obs |
|---|---|---:|---|
| Arruela M3 (calço de foco, sortidas) |  | 18 | ajuste de foco: calços sob as orelhas |
| Arruela M3 DIN 125 |  | 4 | NEMA17: sob os M3 no rebaixo da cabeceira |
| Arruela M3 DIN 125 |  | 2 | diodo 405: carro (sob os M3 de cabeça baixa) |
| Arruela M3 DIN 125 |  | 3 | diodo 405: pontos de mira |
| Arruela M3 DIN 125 |  | 4 | diodo 405: piso (em cima e embaixo) |
| Arruela M3 DIN 125 |  | 4 | monitor fixo: sob os M3 no rebaixo do bloco |
| Arruela M3 DIN 125 |  | 8 | blocos LM8LUU: sob a porca, no plástico |
| Arruela M3 DIN 125 |  | 4 | suporte da porca T8: sob a porca, no plástico |
| Arruela M3 DIN 125 |  | 2 | esquadro de registro: sob a cabeça |
| Arruela M5 DIN 125 |  | 16 | cabeceiras e pilares: sob os M5, no plástico |
| Inserto roscado M3 (heat-set) |  | 12 | colunas da LSU (6 no topo, 6 na base) |
| Inserto roscado M3 x 5,7 (heat-set, furo Ø4,0) |  | 3 | diodo 405: pedestal |
| Inserto roscado M5 (heat-set) |  | 8 | topo dos pilares |
| Mola de compressão Ø5 x 8 (fio 0,5) |  | 3 | diodo 405: entre o carro e o pedestal (bolso de 3 mm) |
| Parafuso M2x4 DIN 912 |  | 2 | diodo 405: fenda -> sela |
| Parafuso M2x6 DIN 912 |  | 4 | diodo 405: placa do driver -> bossas (rosqueia no plástico, furo Ø1,7) |
| Parafuso M2x6 DIN 912 |  | 2 | monitor fixo: placa do TIA -> bloco (rosqueia no plástico, furo Ø1,7) |
| Parafuso M3x10 DIN 912 |  | 2 | diodo 405: pedestal -> piso da LSU (furar Ø3,4) |
| Parafuso M3x10 DIN 912 |  | 2 | esquadro de registro -> mesa (macho M3) |
| Parafuso M3x10 DIN 912 |  | 6 | colunas da LSU -> chapa (por baixo) |
| Parafuso M3x10 DIN 912 |  | 6 | orelhas da LSU -> colunas (no lugar dos Taptite M3x6) |
| Parafuso M3x12 DIN 912 |  | 8 | blocos LM8LUU -> mesa |
| Parafuso M3x16 DIN 912 |  | 4 | NEMA17 -> cabeceira de trás (por dentro, no rebaixo) |
| Parafuso M3x16 DIN 912 |  | 3 | diodo 405: 3 pontos de mira (carro -> pedestal) |
| Parafuso M3x16 DIN 912 |  | 4 | porca T8 -> suporte |
| Parafuso M3x8 DIN 7984 (cabeça baixa) |  | 2 | diodo 405: carro -> sela, por baixo |
| Parafuso M3x8 DIN 912 |  | 4 | monitor fixo: bloco -> chapa do berço (rosca M3 na chapa) |
| Parafuso M3x8 DIN 912 |  | 2 | micro chave -> cabeceira |
| Parafuso M5x10 DIN 912 |  | 8 | chapa do berço -> pilares |
| Parafuso M5x12 DIN 912 |  | 16 | cabeceiras e pilares -> longarinas |
| Parafuso sem cabeça M3x4 com ponta de nylon |  | 1 | diodo 405: trava o módulo na sela (deixa girar) |
| Passa-fio de borracha p/ furo Ø6 |  | 1 | diodo 405: cabo do driver na parede +X da LSU (furar Ø6) |
| Porca M3 |  | 8 | blocos LM8LUU -> mesa |
| Porca M3 |  | 4 | porca T8 -> suporte |
| Porca M3 fina DIN 439 |  | 2 | diodo 405: sob o piso da LSU (pouca folga até a chapa do berço) |
| Porca T M5 rasgo 6 |  | 16 | cabeceiras e pilares -> longarinas |
| Pé adesivo de borracha Ø12×2 (tipo Bumpon) |  | 8 | sob os pés das cabeceiras, 2 por canto |

## Chapas / usinados

| Item | Medida | Qtd | Obs |
|---|---|---:|---|
| Chapa do berço da LSU | 324x171x3 mm | 1 | alumínio 3 mm; rasgo do feixe (largura útil + 20) × 10; abaixo da LSU, acima da placa |
| Fenda do diodo 405 (trocável) |  | 1 | chapa 0,5 mm (latão/alumínio/lâmina); fenda 1 × 5 mm; fazer várias larguras |
| Mesa | 165x160x3 mm | 1 | alumínio ou MDF, 8 furos M3 |
| Sela/dissipador do diodo 405 | 36 × 22 × 16 mm | 1 | alumínio 6061; furo Ø12 H7 passante; roscas M3 (lado, sem-cabeça), 2× M3 x 7 embaixo, 2× M2 x 5 na frente; chanfros 0,5 |

## Impresso 3D

| Item | Medida | Qtd | Obs |
|---|---|---:|---|
| Bloco do LM8LUU |  | 2 | PETG, 2× M3 na mesa |
| Bloco do monitor de potência fixo (BPW34 + TIA) |  | 1 | sob a chapa do berço, ponta +X da varredura; PETG preto |
| Cabeceira da frente (varões + 608 + fim de curso) |  | 1 | PETG, 20% gyroid; prende as longarinas |
| Cabeceira de trás (varões + motor) |  | 1 | PETG, 20% gyroid; prende as longarinas |
| Carro de mira do diodo 405 |  | 1 | PETG 100% na região dos furos; nervura sob o balanço; 3 furos de ajuste + 2 M3 baixos para a sela |
| Coluna da orelha da LSU (topo a 5°) |  | 6 | PETG 40%; 3 alturas (frente/meio/trás), 2 de cada; inserto M3 em cima e embaixo |
| Esquadro de registro da placa (canto frente-esquerda) |  | 1 | 1,4 mm de altura: abaixo da superfície da placa |
| Pedestal do diodo 405 + plataforma do driver |  | 1 | PETG; base segue o piso da LSU; 3 bolsos de mola com inserto M3; 2 oblongos p/ o piso; 4 bossas da placa |
| Pilar do berço da LSU |  | 4 | PETG, 4 perímetros, 40% gyroid; 2× M5 no rasgo de fora da longarina, 2 insertos M5 no topo |
| Suporte da porca T8 |  | 1 |  |

## Outros

| Item | Medida | Qtd | Obs |
|---|---|---:|---|
| Amp. op. MCP6022 (DIP-8, 10 MHz, rail-to-rail) |  | 1 | monitor fixo: transimpedância + filtro/buffer |
| Cabo 4 vias blindado ~0,2 mm² (alimentação, GND, EN, MOD) |  | 1 | diodo 405: driver -> eletrônica principal, malha no GND do driver; comprimento conforme montagem |
| Cabo blindado 3 vias ~0,2 mm², ~0,6 m |  | 1 | monitor de potência: placa do TIA -> Pico (3V3, GND, saída -> ADC) |
| Carcaça de módulo laser Ø12 x 30 p/ diodo 5,6 mm, com célula M9 x 0,5 e lente de vidro 405 nm |  | 1 | comprar sem diodo; latão/cobre; a célula rosqueada é o ajuste de colimação |
| Componentes do driver 405 (MOSFET DPAK, amp. op. SOIC-8, shunt 2512, eletrolítico, trimpot 3296W) |  | 1 | indicativos: definir no esquemático |
| Conector JST-PH 2 vias vertical (base + plugue) |  | 1 | diodo -> driver |
| Conector JST-XH 4 vias entrada lateral (S4B-XH-A + plugue) |  | 1 | entrada do driver |
| Difusor de PTFE 6 × 6 × 1 mm |  | 1 | monitor fixo; alternativa: 2–4 folhas de papel sulfite |
| Diodo laser 405 nm TO-18 Ø5,6 (substitui o de 780 nm) |  | 1 | já disponível; prensado no módulo Ø12; operar a ~80–100 mW; ESD: pinos em curto até soldar |
| Fio de silicone 26 AWG, vermelho e preto |  | 1 | diodo 405: ~15 cm de cada (pinos -> J1) |
| Fotodiodo BPW34 (DIP, Vishay) |  | 1 | monitor de potência fixo |
| Micro chave fim de curso com alavanca (KW12) |  | 1 |  |
| Pasta térmica (não condutiva) |  | 1 | diodo 405: módulo -> sela |
| Placa do driver do laser 405 (projeto próprio) | 26.5 × 40 × 1,6 | 1 | corrente constante + modulação rápida; 4 furos Ø2,4; esquemático a definir (seção 5) |
| Placa perfurada 17 × 17 mm (TIA do monitor) |  | 1 | cortar de uma placa padrão 2,54 mm |
| Resistores e capacitores 0805/PTH sortidos (TIA) |  | 1 | monitor de potência: Rf 10–47 kΩ, Cf 10–100 pF, filtro RC, desacoplamento 100 nF |
| Terminais crimpáveis JST-PH e JST-XH |  | 1 | kit; 2 PH + 4 XH |
| Termo-retrátil Ø1,5 (2:1) |  | 2 | diodo 405: emendas dos pinos, ~6 mm cada |
| Unidade laser Brother LU7176001 (MFC-8890DW / HL-5340D) — doadora |  | 1 | 1 feixe, polígono 6 faces, foco ~18 mm da janela; largura estimada |

## Perfil 2020 — resumo

- **Total: 496.0 mm** (2 peças) — sem contar perda de corte.
- Com perda de 3 mm por corte: 502.0 mm.
- Mãos francesas medidas na aresta longa (comprimento que sai da barra).

### Plano de corte (barras de 1000 mm, serra 3 mm)

| Barra | Cortes (mm) | Sobra (mm) |
|---:|---|---:|
| 1 | 248.0 + 248.0 | 498 |

1 barra(s) de 1000 mm. Se comprar cortado na medida, peça as retas na medida e as mãos francesas no comprimento da aresta longa.
