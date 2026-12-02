# Lista de materiais — PCB Laser (v2 MVP)

> Gerado por `cad/bom.py` a partir de `cad/mvp.FCStd`. Não edite à mão:
> rode o gerador (ou o próprio `bom.py`) de novo.

## Totais de compra

Soma de cada peça em todos os usos (perfil e varão em mm, sem perda de corte).

| Categoria | Item | Total | Usos |
|---|---|---:|---|
| Perfil 2020 | Perfil 2020 B-type rasgo 6 | **506.0 mm (2 pç)** | longarina |
| Movimento linear | Rolamento linear LM8LUU (longo) | **2 un** |  |
| Movimento linear | Varão retificado Ø8 h6 | **506.0 mm (2 pç)** |  |
| Transmissão | Acoplador flexível 5x8 | **1 un** |  |
| Transmissão | Anel de trava Ø8 com parafuso (shaft collar) | **2 un** | fuso, um de cada lado do 608: segura o empuxo nos dois sentidos |
| Transmissão | Fuso trapezoidal Tr8 (passo conforme Params) | **223.5 mm (1 pç)** | ponta Ø8 lisa no mancal; normalmente vendido com a porca |
| Transmissão | Motor de passo NEMA17 | **1 un** | já disponível — sem custo |
| Transmissão | Porca T8 anti-backlash (POM, com mola) | **1 un** | no suporte com folga radial: desacopla o wobble do fuso |
| Transmissão | Rolamento 608ZZ | **1 un** | mancal do fuso na cabeceira |
| Fixação | Arruela M3 (calço de foco, sortidas) | **18 un** | ajuste de foco: calços sob as orelhas |
| Fixação | Inserto roscado M3 (heat-set) | **15 un** | colunas da LSU (6 no topo, 6 na base); diodo 405: pedestal (3 pontos de mira) |
| Fixação | Inserto roscado M5 (heat-set) | **8 un** | topo dos pilares |
| Fixação | Mola de compressão Ø5 x 8 (fio 0,5) | **3 un** | diodo 405: entre o carro e o pedestal |
| Fixação | Parafuso M2x4 | **2 un** | diodo 405: fenda -> sela (rosca M2 na sela) |
| Fixação | Parafuso M3x10 DIN 912 | **18 un** | NEMA17 -> cabeceira de trás (por dentro, no rebaixo); esquadro de registro -> mesa (macho M3); colunas da LSU -> chapa (por baixo); orelhas da LSU -> colunas (no lugar dos Taptite M3x6) |
| Fixação | Parafuso M3x10 DIN 912 + porca | **2 un** | diodo 405: pedestal -> piso da LSU (furar o piso) |
| Fixação | Parafuso M3x12 DIN 912 | **8 un** | blocos LM8LUU -> mesa |
| Fixação | Parafuso M3x16 DIN 912 | **7 un** | porca T8 -> suporte; diodo 405: carro -> pedestal (3 pontos de mira) |
| Fixação | Parafuso M3x8 DIN 912 | **4 un** | micro chave -> cabeceira; diodo 405: carro -> sela (rosca M3 na sela) |
| Fixação | Parafuso M5x10 DIN 912 | **8 un** | chapa do berço -> pilares |
| Fixação | Parafuso M5x12 ISO 7380 | **16 un** | cabeceiras e pilares -> longarinas |
| Fixação | Parafuso sem cabeça M3x4 ponta de nylon | **1 un** | diodo 405: trava o módulo na sela (deixa girar) |
| Fixação | Porca M3 | **12 un** | blocos LM8LUU -> mesa; porca T8 -> suporte |
| Fixação | Porca T M5 rasgo 6 | **16 un** | cabeceiras e pilares -> longarinas |
| Fixação | Pé adesivo de borracha Ø12×2 (tipo Bumpon) | **8 un** | sob os pés das cabeceiras, 2 por canto |
| Chapas / usinados | Chapa do berço da LSU | **1 un** | alumínio 3 mm; rasgo do feixe (largura útil + 20) × 10; abaixo da LSU, acima da placa |
| Chapas / usinados | Fenda do diodo 405 (trocável) | **1 un** | chapa 0,5 mm (latão/alumínio/lâmina); fenda 1 × 5 mm; fazer várias larguras |
| Chapas / usinados | Mesa | **1 un** | alumínio ou MDF, 8 furos M3 |
| Chapas / usinados | Sela/dissipador do diodo 405 | **1 un** | alumínio; furo Ø12 passante (broca + alargador), topo serrado acima do eixo; rosca M3 de lado e embaixo, M2 na frente |
| Impresso 3D | Bloco do LM8LUU | **2 un** | PETG, 2× M3 na mesa |
| Impresso 3D | Cabeceira da frente (varões + 608 + fim de curso) | **1 un** | PETG, 20% gyroid; prende as longarinas |
| Impresso 3D | Cabeceira de trás (varões + motor) | **1 un** | PETG, 20% gyroid; prende as longarinas |
| Impresso 3D | Carro de mira do diodo 405 | **1 un** | PETG; 3 furos de ajuste + 2 M3 para a sela |
| Impresso 3D | Coluna da orelha da LSU (topo a 5°) | **6 un** | PETG 40%; 3 alturas (frente/meio/trás), 2 de cada; inserto M3 em cima e embaixo |
| Impresso 3D | Esquadro de registro da placa (canto frente-esquerda) | **1 un** | 1,4 mm de altura: abaixo da superfície da placa |
| Impresso 3D | Pedestal do diodo 405 | **1 un** | PETG; base segue o piso da LSU; 3 insertos M3; ranhura do driver |
| Impresso 3D | Pilar do berço da LSU | **4 un** | PETG, 4 perímetros, 40% gyroid; 2× M5 no rasgo de fora da longarina, 2 insertos M5 no topo |
| Impresso 3D | Suporte da porca T8 | **1 un** |  |
| Outros | Diodo laser 405 nm TO-18 Ø5,6 (substitui o de 780 nm) | **1 un** | prensado no módulo Ø12; operar a ~80–100 mW |
| Outros | Driver do laser 405 nm (projeto próprio) | **1 un** | corrente constante + modulação; fora da LSU, na saída do chicote (+X), fios ≤ 10 cm |
| Outros | Micro chave fim de curso com alavanca (KW12) | **1 un** |  |
| Outros | Módulo laser Ø12 x 30 (carcaça + lente de vidro 405 nm M9 x 0,5) | **1 un** | comprar sem diodo ou retirar o que vier; lente rosqueada = ajuste de colimação |
| Outros | Unidade laser Brother LU7176001 (MFC-8890DW / HL-5340D) | **1 un** | doadora |

## Filamento das peças impressas (estimativa)

PETG 1.75 mm, 1.27 g/cm³; casca 1.2 mm (perímetros + topo/fundo), preenchimento 30% (40% em torres e esquadros, 20% nas cabeceiras). Calculado do sólido do CAD: erro típico ±15%; o valor exato sai do fatiador.

| Peça | Qtd | g (total) | m (total) |
|---|---:|---:|---:|
| Pilar do berço da LSU | 4 | 83 | 27.2 |
| Cabeceira de trás (varões + motor) | 1 | 82 | 26.9 |
| Cabeceira da frente (varões + 608 + fim de curso) | 1 | 66 | 21.6 |
| Bloco do LM8LUU | 2 | 29 | 9.6 |
| Coluna da orelha da LSU (topo a 5°) | 6 | 22 | 7.1 |
| Pedestal do diodo 405 | 1 | 13 | 4.1 |
| Suporte da porca T8 | 1 | 12 | 4.0 |
| Carro de mira do diodo 405 | 1 | 6 | 2.0 |
| Esquadro de registro da placa (canto frente-esquerda) | 1 | 1 | 0.3 |
| **Total** | | **314** | **102.8** |
| Com 10% de perda (suporte, purga, teste) | | **346** | **113.1** |

# Detalhe por uso

## Perfil 2020

| Item | Medida | Qtd | Obs |
|---|---|---:|---|
| Perfil 2020 B-type rasgo 6 — longarina | 253.0 mm | 2 | corte reto |

## Movimento linear

| Item | Medida | Qtd | Obs |
|---|---|---:|---|
| Rolamento linear LM8LUU (longo) | Ø8×Ø15×45 | 2 |  |
| Varão retificado Ø8 h6 | 253 mm | 2 |  |

## Transmissão

| Item | Medida | Qtd | Obs |
|---|---|---:|---|
| Acoplador flexível 5x8 | Ø19x25 | 1 |  |
| Anel de trava Ø8 com parafuso (shaft collar) |  | 2 | fuso, um de cada lado do 608: segura o empuxo nos dois sentidos |
| Fuso trapezoidal Tr8 (passo conforme Params) | 224 mm | 1 | ponta Ø8 lisa no mancal; normalmente vendido com a porca |
| Motor de passo NEMA17 | corpo 40 mm | 1 | já disponível — sem custo |
| Porca T8 anti-backlash (POM, com mola) |  | 1 | no suporte com folga radial: desacopla o wobble do fuso |
| Rolamento 608ZZ | 8×22×7 | 1 | mancal do fuso na cabeceira |

## Fixação

| Item | Medida | Qtd | Obs |
|---|---|---:|---|
| Arruela M3 (calço de foco, sortidas) |  | 18 | ajuste de foco: calços sob as orelhas |
| Inserto roscado M3 (heat-set) |  | 12 | colunas da LSU (6 no topo, 6 na base) |
| Inserto roscado M3 (heat-set) |  | 3 | diodo 405: pedestal (3 pontos de mira) |
| Inserto roscado M5 (heat-set) |  | 8 | topo dos pilares |
| Mola de compressão Ø5 x 8 (fio 0,5) |  | 3 | diodo 405: entre o carro e o pedestal |
| Parafuso M2x4 |  | 2 | diodo 405: fenda -> sela (rosca M2 na sela) |
| Parafuso M3x10 DIN 912 |  | 4 | NEMA17 -> cabeceira de trás (por dentro, no rebaixo) |
| Parafuso M3x10 DIN 912 |  | 2 | esquadro de registro -> mesa (macho M3) |
| Parafuso M3x10 DIN 912 |  | 6 | colunas da LSU -> chapa (por baixo) |
| Parafuso M3x10 DIN 912 |  | 6 | orelhas da LSU -> colunas (no lugar dos Taptite M3x6) |
| Parafuso M3x10 DIN 912 + porca |  | 2 | diodo 405: pedestal -> piso da LSU (furar o piso) |
| Parafuso M3x12 DIN 912 |  | 8 | blocos LM8LUU -> mesa |
| Parafuso M3x16 DIN 912 |  | 4 | porca T8 -> suporte |
| Parafuso M3x16 DIN 912 |  | 3 | diodo 405: carro -> pedestal (3 pontos de mira) |
| Parafuso M3x8 DIN 912 |  | 2 | micro chave -> cabeceira |
| Parafuso M3x8 DIN 912 |  | 2 | diodo 405: carro -> sela (rosca M3 na sela) |
| Parafuso M5x10 DIN 912 |  | 8 | chapa do berço -> pilares |
| Parafuso M5x12 ISO 7380 |  | 16 | cabeceiras e pilares -> longarinas |
| Parafuso sem cabeça M3x4 ponta de nylon |  | 1 | diodo 405: trava o módulo na sela (deixa girar) |
| Porca M3 |  | 8 | blocos LM8LUU -> mesa |
| Porca M3 |  | 4 | porca T8 -> suporte |
| Porca T M5 rasgo 6 |  | 16 | cabeceiras e pilares -> longarinas |
| Pé adesivo de borracha Ø12×2 (tipo Bumpon) |  | 8 | sob os pés das cabeceiras, 2 por canto |

## Chapas / usinados

| Item | Medida | Qtd | Obs |
|---|---|---:|---|
| Chapa do berço da LSU | 324x172x3 mm | 1 | alumínio 3 mm; rasgo do feixe (largura útil + 20) × 10; abaixo da LSU, acima da placa |
| Fenda do diodo 405 (trocável) |  | 1 | chapa 0,5 mm (latão/alumínio/lâmina); fenda 1 × 5 mm; fazer várias larguras |
| Mesa | 165x160x3 mm | 1 | alumínio ou MDF, 8 furos M3 |
| Sela/dissipador do diodo 405 | 36 × 23 × 18 | 1 | alumínio; furo Ø12 passante (broca + alargador), topo serrado acima do eixo; rosca M3 de lado e embaixo, M2 na frente |

## Impresso 3D

| Item | Medida | Qtd | Obs |
|---|---|---:|---|
| Bloco do LM8LUU |  | 2 | PETG, 2× M3 na mesa |
| Cabeceira da frente (varões + 608 + fim de curso) |  | 1 | PETG, 20% gyroid; prende as longarinas |
| Cabeceira de trás (varões + motor) |  | 1 | PETG, 20% gyroid; prende as longarinas |
| Carro de mira do diodo 405 |  | 1 | PETG; 3 furos de ajuste + 2 M3 para a sela |
| Coluna da orelha da LSU (topo a 5°) |  | 6 | PETG 40%; 3 alturas (frente/meio/trás), 2 de cada; inserto M3 em cima e embaixo |
| Esquadro de registro da placa (canto frente-esquerda) |  | 1 | 1,4 mm de altura: abaixo da superfície da placa |
| Pedestal do diodo 405 |  | 1 | PETG; base segue o piso da LSU; 3 insertos M3; ranhura do driver |
| Pilar do berço da LSU |  | 4 | PETG, 4 perímetros, 40% gyroid; 2× M5 no rasgo de fora da longarina, 2 insertos M5 no topo |
| Suporte da porca T8 |  | 1 |  |

## Outros

| Item | Medida | Qtd | Obs |
|---|---|---:|---|
| Diodo laser 405 nm TO-18 Ø5,6 (substitui o de 780 nm) |  | 1 | prensado no módulo Ø12; operar a ~80–100 mW |
| Driver do laser 405 nm (projeto próprio) |  | 1 | corrente constante + modulação; fora da LSU, na saída do chicote (+X), fios ≤ 10 cm |
| Micro chave fim de curso com alavanca (KW12) |  | 1 |  |
| Módulo laser Ø12 x 30 (carcaça + lente de vidro 405 nm M9 x 0,5) |  | 1 | comprar sem diodo ou retirar o que vier; lente rosqueada = ajuste de colimação |
| Unidade laser Brother LU7176001 (MFC-8890DW / HL-5340D) — doadora |  | 1 | 1 feixe, polígono 6 faces, foco ~18 mm da janela; largura estimada |

## Perfil 2020 — resumo

- **Total: 506.0 mm** (2 peças) — sem contar perda de corte.
- Com perda de 3 mm por corte: 512.0 mm.
- Mãos francesas medidas na aresta longa (comprimento que sai da barra).

### Plano de corte (barras de 1000 mm, serra 3 mm)

| Barra | Cortes (mm) | Sobra (mm) |
|---:|---|---:|
| 1 | 253.0 + 253.0 | 488 |

1 barra(s) de 1000 mm. Se comprar cortado na medida, peça as retas na medida e as mãos francesas no comprimento da aresta longa.
