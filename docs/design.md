# PCB Laser — Documento de Design

> Rascunho inicial · 2026-12-01 · status: **em discussão**

Exposição direta de fotorresiste (dry film) para fabricação caseira de PCB, usando
um diodo laser 405 nm (TO18) e varredura por **espelho poligonal + mesa linear**.

Para trabalhar no modelo atual, consulte as [convenções do CAD](context/CAD.md) e o
[guia de validação e geração de artefatos](context/TESTS.md). Os alvos e cálculos
deste rascunho não são resultados medidos.

---

## 1. Objetivo e escopo

| Item | Alvo |
|---|---|
| Processo | Exposição de fotorresiste → revelação → corrosão |
| Substratos | Dry film (principal); placa pré-sensibilizada; máscara de solda UV (futuro) |
| Área útil | **150 (X, varredura) × 150 mm (Y, mesa)** — cabe placa 10 × 15 cm em qualquer orientação |
| Trilha / espaçamento mínimo | 0,15–0,2 mm |
| Tamanho de pixel | 25 µm (endereçamento); ponto real 40–60 µm |
| Tempo por placa | ~7 min (150 × 150 mm, dry film; a confirmar) |

**Fora de escopo:** ablação de tinta/toner ou de cobre — exige watts (ou laser de
fibra/UV DPSS), muito acima de um diodo TO18 405 nm.

> Observação: 405 nm é violeta, não UV propriamente. O dry film tem pico de
> sensibilidade em ~350–380 nm; 405 nm funciona na borda da curva, então a dose
> necessária é maior (estimativa ~100 mJ/cm², a validar com escala de exposição).

---

## 2. Decisão de arquitetura

Opções avaliadas:

| Opção | Prós | Contras |
|---|---|---|
| **A) Polígono + mesa Y (escolhida)** | Exposição uniforme, repetível; f-theta vem da LSU; barato; comprovado (LDGraphy, Hexastorm) | Timing crítico; erro entre faces do polígono |
| B) Galvo XY | Sem mesa; vetor ou raster | f-theta 405 nm cara; galvos baratos têm drift e não-linearidade (0,5 % em 100 mm = 0,5 mm) |
| C) Galvo 1D + mesa | Calibração 1D simples | Galvo ainda mais lento/caro que polígono para raster |

### Ideia central: reaproveitar a LSU de uma impressora laser

A *Laser Scanning Unit* de impressora laser já contém:

- motor do polígono (4–6 faces) com driver integrado;
- **lente f-theta** (campo plano, linha ~216 mm);
- **sensor BD** (*beam detect*) — sinal de início de linha;
- espelhos de dobra alinhados.

O diodo original (780 nm) costuma ser **TO18 Ø5,6 mm**, o mesmo encapsulamento do
nosso. Plano: trocar pelo diodo 405 nm e refocar o colimador. A f-theta foi
projetada para 780 nm → haverá deslocamento de foco e de escala, corrigidos por
ajuste do colimador + tabela de linearidade em software.

### Tamanho da área útil: 150 × 150 mm

- **X (varredura) = 150 mm:** usar ~70 % do centro da linha de ~216 mm da LSU, onde a
  f-theta é mais linear e o foco mais uniforme. Menos correção de software.
- **Y (mesa) = 150 mm:** curso de mesa é barato; aumentar Y quase não custa nada.
- 10 × 15 cm é tamanho comercial comum de placa virgem (fenolite/fibra).
- Expansão futura: X até ~200 mm usando mais da linha da LSU + LUT de linearidade.

### Escolha da impressora doadora

- Procurar **laser monocromática, simples, 600 dpi** (modelos de entrada antigos).
- **Evitar impressoras LED** (ex.: Oki e algumas de outras marcas): não têm polígono.
- Evitar laser colorida: LSU com 4 feixes, mais complexa.
- Anotar marca/modelo da LSU e do motor do polígono para achar a pinagem.

---

## 3. Diagrama de blocos

```
 [Diodo 405nm TO18] → colimador → (fenda/abertura)
          ↓
 [Polígono da LSU] → [f-theta] → linha de varredura (eixo X)
          ↓                            ↓
   sensor BD (sync)            placa com dry film
                                       ↑
              mesa Y: trilho linear + fuso + motor de passo

 PC (Gerber → bitmap) ──USB──> RP2040/RP2350
                                 ├─ PIO: clock de pixel → driver do laser
                                 ├─ PIO: captura BD (timestamp por face)
                                 ├─ CLK/START/LOCK do motor do polígono
                                 └─ STEP/DIR → TMC2209 → mesa Y
```

---

## 4. Contas de projeto

### 4.0 Diodo disponível

Diodo genérico TO18 Ø5,6 mm, **405 nm, 150 mW anunciado** (AliExpress, ~R$ 12).
Especificações do anúncio não verificadas; valores típicos para essa classe:

| Parâmetro | Típico (a medir) |
|---|---|
| Corrente de limiar | ~30–40 mA |
| Corrente de operação (150 mW) | ~130–180 mA |
| Tensão direta | ~4,5–5,5 V |
| Modo | **Multimodo** (eixo lento) — provável |
| Pinagem | Identificar (LD+/LD−/PD; pode ter fotodiodo monitor ou não) |

Consequências:

- Potência sobra para dry film → dá para **sacrificar potência numa abertura/fenda**
  para afinar o ponto no eixo lento.
- Operar abaixo do nominal (~80–100 mW) aumenta muito a vida útil de diodo
  genérico. Começar com limite de corrente baixo e subir medindo.
- Caracterizar: curva P × I (com medidor de potência ou fotodiodo calibrado),
  tamanho do ponto após a f-theta.

### 4.1 Energia (manda no tempo total)

- Dose: ~100 mJ/cm² × 225 cm² (15 × 15) = **~22 J**
- Potência na placa: ~80 mW (diodo de 150 mW, operado com folga, menos perdas
  na óptica e na abertura)
- Fração útil da varredura: ~70 % (150 mm de ~216 mm)
- Tempo ≈ 22 J / (0,08 W × 0,7) ≈ **~7 min** (dose real a confirmar na escala de exposição)

### 4.2 Multipassada

O motor da LSU tem faixa de rotação limitada (PLL) e não roda devagar. Logo:

- mesa Y lenta (~0,4 mm/s);
- cada linha de 25 µm recebe **~15–20 passadas**;
- efeito colateral bom: média dos erros entre faces e do ruído de potência.

### 4.3 Clock de pixel

- 6 faces × 3000–6000 RPM → 300–600 linhas/s
- 4000 pixels em ~40 % do período de linha → **~2–5 MHz**

### 4.4 Ponto e foco

- Spot: d ≈ 4·M²·λ·f / (π·D). Com M²≈1 → ~20 µm; diodos multimodo (M² 5–10 no
  eixo lento) → 100–200 µm. **Maior risco do projeto.** Mitigações: abertura/fenda,
  prisma anamórfico, ou diodo monomodo de menor potência (20–50 mW basta).
- Profundidade de foco com ponto ~40 µm: alguns mm → espessura/empeno da placa
  não é problema.

---

## 5. Eletrônica

| Bloco | Proposta | Notas |
|---|---|---|
| MCU | RP2040 / RP2350 (Pico) | PIO para pixel clock e captura do BD; USB nativo |
| Motor do polígono | Driver original da LSU | Pinagem típica: +24 V, GND, START, CLK, LOCK (identificar por modelo) |
| Driver do laser | **Projeto próprio**: corrente constante + chaveamento rápido (MOSFET) ou bias perto do limiar + modulação | Drivers TTL comerciais ~50 kHz são lentos demais |
| Mesa Y | TMC2209 + NEMA17 | Microstep 1/16 |
| Segurança | Interlock da tampa cortando o laser **por hardware** | Independente do firmware |
| Alimentação | 24 V (motor LSU, mesa) + 5 V/3,3 V lógica | |

---

## 6. Mecânica

- Guias: **2 varões Ø8 + 4 LM8UU** (substituiu MGN12 por custo) + fuso Tr8×2.
- Mesa **flutuante** acoplada ao fuso (como LDGraphy) para isolar oscilação do fuso.
- Exposição sempre no mesmo sentido → folga do fuso irrelevante.
- Esquadro Y × linha de varredura: ajuste mecânico grosso + correção em software.
- Caixa fechada (estanque à luz; dry film é sensível) com interlock.

### 6.1 Protótipo CAD (v1b — compacto, varões + mão francesa)

> As versões v0 e v1 foram removidas do repositório; os caminhos `cad/versions/v1/` e `cad/archive/` abaixo existem no git até o commit `c4d5ff2` (`git show c4d5ff2:<caminho>`).

- Arquivo: `cad/versions/v1/main_v1.FCStd`, gerado por `cad/versions/v1/gen_prototype.py`
  (congelado; veja o README da pasta antes de regenerar).
- Lista de materiais: `cad/bom.py` classifica as peças do modelo por nome, soma as
  ferragens não modeladas (planilha `BOM_Extra`) e gera a BOM da v1 em
  `cad/versions/v1/` (`docs/bom.md`, `bom.csv`, `bom_totais.csv`).
- **Perfil 2020: 1155,2 mm em 6 peças (2 barras de 1 m)** — era 2179,7 mm antes da
  revisão v1b (base mais curta e estreita, sem travessa superior, sem mãos francesas
  do topo nem as de trás, travessas da base entre as longarinas).
- A v0 (MGN12, 4 colunas, 320 × 420 mm) está em `cad/archive/`.
- **Base:** 2 longarinas 2020 no chão + 2 travessas de 140 mm **entre elas, na mesma
  altura** (z 0–20), de topo nas faces internas: 1 cantoneira no canto interno + 1
  M5×30 de topo por junta (macho M5 no núcleo da travessa, furo de acesso Ø10 na
  face externa da longarina). Cortes das travessas precisam sair no esquadro.
  Pegada **230 × 278 mm** (+ ~45 mm do motor atrás). O comprimento é **derivado do
  curso**: curso = placa + 10 = 160 mm; nas duas pontas o bloco do LM8UU para a
  2 mm do SK8. Atrás a mesa passa **por cima** da placa do motor (topo z 61) e do
  NEMA17 (z 13,8–56,1).
- **Pórtico:** 2 colunas de 109,6 mm sob a parte traseira da LSU (centro em Y = 194,
  `portal_dy` = 55 mm atrás da linha de varredura; `None` = logo atrás da LSU). A LSU fica
  **em balanço à frente** das colunas (~55 mm até o centro dela). A **chapa da LSU
  (alumínio 6 mm, 240 × 140) é a travessa**: M5 no núcleo de cada coluna (macho M5
  no furo de 4,2) + 1 esquadro impresso de 40 mm por coluna (face interna, rigidez
  em X — direção da varredura). Em Y, **2 mãos francesas** 2020 a 45° na frente das
  colunas (coluna→longarina, perna 60 mm), trabalhando à compressão sob o peso em
  balanço. As de trás saíram (`brace_back=True` volta com elas).
- **Mãos francesas impressas** (`brace_type="print"`, padrão): esquadro vazado PETG de 70 mm
  (abas 6 mm, largura 20 mm), 4× ISO 7380 M5×10 + porca T cada; substituem as de 2020 e a
  cantoneira frontal da coluna (`brace_type="2020"` volta às de alumínio). No topo, cada coluna
  tem 2 esquadros de 40 mm sob a chapa da LSU: lateral (rigidez em X) e frontal (rigidez em Y).
  - A chapa precisa ser rígida: se for acrílico/impressa, voltar a travessa
    superior. Janela de 120 × 10 mm para o feixe.
- **Mesa:** 130 × 160 mm sobre 4 LM8UU (a ±25 mm do centro) em blocos impressos;
  2 varões Ø8 × 278 mm a x = ±50 em SK8 sobre as travessas (eixo em z = 40). A mesa
  fica em z = 62 e passa **por cima** dos SK8 (topo 52,8) e da placa do motor.
  Fuso Tr8×2 central em z = 35 (`screw_z=None` = topo da travessa + 15), KP08 direto sobre a travessa da frente, NEMA17 atrás
  em placa impressa.
- Plano focal (topo da placa) em z = 69,6 mm; fundo da LSU em z = 149,6 mm
  (`lsu_focus` = 80 mm, **chutado — medir na LSU real**).
- Linha de varredura em Y = 139 (meio do curso). Curso verificado sem colisão para
  `table_pos` de 59 a 219 mm.
- Fixações: 6 cantoneiras + 16 M5×8 + 16 porcas T nas juntas retas, + 4 M5×30 de
  topo nas travessas.
- **Pontas das mãos francesas — M5 passante** (`brace_fix="bolt"`): DIN 912 M5×16
  perpendicular à face de apoio, atravessando a ponta em meia-esquadria até uma
  porca T no rasgo do apoio. Furo Ø5,5 + rebaixo Ø10 (assento a 11 mm da face)
  aberto pela face externa da mão francesa. 4 parafusos + 4 porcas T.
  - Alternativa descartada (ainda no gerador): `brace_fix="print"`/`"both"` adiciona
    placas impressas 45° nas faces laterais externas.
- Fuso **Tr8×2, 1 entrada** (ISO 2904: flanco 30°, núcleo Ø5,5, crista 0,73 mm),
  com hélice real. `screw_pitch`/`screw_starts` em `P` (Tr8×8 = `screw_starts=4`);
  `screw_threaded=False` gera cilindro liso (regenera mais rápido).
  - Por que avanço 2: 0,625 µm por micropasso (1/16) e fuso autotravante; a
    velocidade exigida é baixa (~0,4 mm/s), então avanço 8 não traz vantagem.
- Componentes com geometria de catálogo no pacote `cad/parts/`:
  - `profiles.py` — perfil 2020 B-type rasgo 6, `brace_2020()` (mão francesa)
  - `linear_motion.py` — varão, LM8UU, SK8, bloco LM8UU impresso, MGN12/MGN12H,
    fuso Tr8 roscado, porca de flange, acoplador 5→8, KP08
  - `motors.py` — NEMA17 (eixo com chato em D)
  - `fasteners.py` — cantoneira 2020, porca T M5 (rasgo 6), ISO 7380 M5,
    `corner_joint_2020()`

---

### 6.2 Revisão crítica da estrutura (v1c)

O que mais importa numa exposição por varredura: o **ponto do laser não pode andar em
relação à placa** durante a exposição. Erro em Y (entre linhas) vira listras (banding);
erro em X desloca a imagem; erro em Z tira de foco. Pontos fracos encontrados e o que foi feito:

| # | Problema | Efeito | Ação |
|---|----------|--------|------|
| 1 | Pórtico sem contraventamento em X: a base das colunas só tem peças no plano Y (esquadro + cantoneira), quase uma articulação em X | LSU balança na direção da varredura com a vibração do polígono | **Feito:** chapa de alumínio 3 mm atrás das colunas (`portal_shear`), z 77,6–143,6 (a mesa passa por baixo), 6× M5x8 + porca T; janela central para cabos |
| 2 | Coluna apoiada na longarina sem parafuso axial | junta da base depende só das porcas T | **Feito:** M5x30 por baixo, atravessando a longarina (Ø5,5) até o núcleo da coluna (macho M5), com arruela (`column_bolt`) |
| 3 | LSU em balanço ~55 mm à frente das colunas | balanço da LSU em Y (pior eixo: banding) | **Feito em parte:** esquadro frontal do topo até 50 mm (`gusset_front`), limitado pela mão francesa da base: com o berço de foco a coluna encurtou e ele ficou com 38,6 mm. O certo é aproximar as colunas da linha de varredura |
| 4 | Base direto sobre a bancada; cabeças dos M5 por baixo | vibração da bancada passa direto; base não assenta | **Feito:** 4 pastilhas de borracha Ø12×6 sob as longarinas (`pad_h`; os pés integrados às cabeceiras, `feet`, foram tirados) |
| 5 | Wobble/folga do fuso vai direto para a mesa | banding periódico (passo de 2 mm) e erro na ida e volta | **BOM:** porca T8 anti-backlash; suporte com folga radial (desacoplar o wobble). Falta modelar |
| 6 | Sem ajuste de foco/nivelamento da LSU | foco a 405 nm é desconhecido; linha precisa ficar paralela à mesa | **Feito:** berço de alumínio 4 mm sobre 3 pontos (`lsu_level`): M4x35 escareado + mola Ø8 + porca serrilhada por baixo da chapa e contra-porca autotravante. Vão nominal 10 mm, foco ±5 mm. 2 pontos atrás (x ±80) acertam o foco ao longo da linha; 1 na frente, no centro, acerta a inclinação em Y. A chapa da LSU desceu 14 mm (coluna 123,6 → 109,6; 2020 = 1155,2 mm) |
| 7 | Sem fim de curso em Y | sem referência repetível (multipassada, dupla face) | **Feito:** chave óptica de fenda (TCST2103) num suporte impresso na travessa da frente (x = −35,5, entre o KP08 e o SK8; M5 + porca T) e bandeira impressa sob a mesa (M3). Home na frente: no início do curso a bandeira está na fenda (`endstop`) |
| 8 | Sem referência para a placa na mesa | registro da placa / dupla face | **Feito:** esquadro impresso no canto frente-esquerda (1,4 mm, abaixo da superfície da placa: não faz sombra; 2× M3 escareado) + 2 pinos Ø3 em X = 0, a 5 mm da frente e de trás (`registration`). Dupla face: virar a placa em torno do eixo Y; os furos Ø3 caem nos mesmos pinos |
| 9 | 405 nm exposto | segurança (olhos) e luz parasita | **Pendente:** carenagem opaca (tampa basculante + interlock no laser) |

Ver o efeito de cada reforço: os parâmetros acima voltam ao estado anterior se forem `False`.

### 6.3 LSU de exemplo (modelo típico)

`cad/versions/v1/parts/lsu.py` modela uma LSU **típica** de laser A4 monocromática compacta (classe
HP P1102 / Canon LBP6000 / Brother HL-1110). Não achei desenho cotado público dessas
unidades, então as **medidas são estimadas** e devem ser conferidas na doadora:

- Carcaça plástica 220 × 130 × 45 mm, tampa de chapa; 3 ressaltos M3 por baixo (presos
  ao berço de ajuste de foco).
- Caminho do feixe (arranjo clássico das patentes de LSU): diodo + colimador → lente
  cilíndrica → **polígono de 4 faces** (lado 20 mm, no motor com placa própria) → **lente
  f-theta** plástica (140 mm) → **espelho dobrador 45°** → janela de saída no fundo.
- A janela fica **perto da frente** (20 mm, `lsu_exit`): a LSU agora fica quase toda atrás da
  linha de varredura, com o centro a ~10 mm das colunas. O balanço do pórtico praticamente
  sumiu (antes a LSU era centrada na linha).
- Sensor **BD** no início da linha: espelhinho + placa na parede esquerda. Placa do driver
  do laser na parede direita, por fora.
- Diodo: **405 nm TO-18** no lugar do de 780 nm (refocar o colimador).
- Ajuste de foco: 2 pontos na frente (x ±98, perto da linha: foco ao longo da linha) + 1
  atrás, no centro, atrás da chapa de contraventamento. A chapa da LSU vai de y 119 a 249.

### 6.4 v2 MVP — simples, barata e compacta

A v1 está congelada em `cad/versions/v1/` (modelo, código, BOM e este documento como
estavam). A v2 é um gerador separado: `cad/gen_mvp.py` (parâmetros em `cad/mvp_params.py`, peças em `cad/parts/`) → `cad/mvp.FCStd`, BOM em
`docs/bom_v2.md` / `cad/gerados/bom_v2*.csv`.

**Checagem automática** (`cad/checks.py`): rode depois de cada mudança. Pelo terminal,
sem abrir a interface, `cad/checar.sh` confere o `mvp.FCStd` salvo e `cad/checar.sh --gerar`
gera de novo antes (~7 s). Dentro do FreeCAD, use
`__file__ = "<repo>/cad/checks.py"; exec(open(__file__).read())`. Ela confere:

- peças válidas e impressas que cabem na impressora (220 × 220 × 250);
- colisões entre as peças fixas e da mesa em 9 posições do curso;
- folgas da mesa ao longo do curso (reprova abaixo de 1 mm) e as folgas da LSU (chapa,
  colunas, pilares, calços);
- placa no plano focal, linha cobrindo a largura útil e curso levando a placa inteira pela
  linha;
- paredes das peças impressas (`cad/analise/wall_thickness.py`): de pontos a cada ~0,7 mm da
  superfície sai um raio para dentro, e a distância até ele sair do outro lado é a espessura
  local. Pega parede fina e também furo, rebaixo ou alojamento de porca perto de uma face ou de
  outro furo. Reprova abaixo de 0,8 mm (menos de 2 perímetros com bico 0,4) e avisa abaixo de
  1,2 mm. Uma mancha menor que 0,5 mm² não conta, e paredes finas de propósito vão em
  `WALL_OK` no `checks.py`. Leva ~4 min com todas as peças, então o resultado de cada uma
  fica em `.cache/paredes.json` (chave = hash da geometria): só as peças que mudaram são
  recalculadas. `CHECKS_PAREDES_TUDO=1 cad/checar.sh` refaz todas e `CHECKS_RAPIDO=1` pula;
  para ver no FreeCAD onde fica a parede mínima de cada peça, rode no console (com o `mvp`
  aberto) `PECAS = "mesa"` (ou `"lsu"`, ou nada para todas) e
  `__file__ = "<repo>/cad/analise/marcar_paredes.py"; exec(open(__file__).read())`: ele cria o grupo
  "Paredes mínimas" com um ponto, o segmento que atravessa a parede e uma etiqueta por peça
  (vermelho reprova, laranja aviso, verde ok), a partir da última checagem;
- filamento por peça.

Termina com `RESULTADO: OK` ou `FALHOU` (o script sai com código 1) e grava o relatório
[checagem.md](checagem.md), com os problemas no topo e tabelas de paredes por peça e de filamento. O `checar.sh` usa o
`freecadcmd` do FreeCAD aberto. Com o FreeCAD fechado, ele precisa do AppImage extraído
(`--appimage-extract` em `~/Applications`, ~3 GB). Se usar `--gerar` com o `mvp` aberto na
GUI, recarregue o documento lá depois.

![v2 MVP](fotos_v2/00_v2_iso.png)

![v2 MVP, outro ângulo](fotos_v2/00_v2_lado.png)

**Ideia:** só **2 perfis 2020** (as longarinas). Todo o resto que amarra a estrutura é
impresso ou chapa: duas **cabeceiras** fecham o retângulo e seguram os varões, e um
**berço baixo** (chapa sobre 4 pilares) leva a LSU **Brother LU7176001** (ver 6.5). Da v1
ficou só a ideia da LSU fixa com a mesa passando por baixo.

| | v1 | v2 MVP |
|---|---|---|
| Área útil | 150 × 150 | **150 × 150** (X × Y), igual |
| Base | 230 × 278 (H de 2020) | **180 × 248** + motor ~40 mm atrás |
| Perfil 2020 | 1155 mm, 6 peças | **496 mm, 2 peças** (1 barra de 1 m) |
| Guias | Ø8 + 4 LM8UU em blocos duplos | Ø8 + **2 LM8LUU** (1 por lado) |
| Mancal do fuso | KP08 | **608ZZ** dentro da cabeceira |
| LSU | típica A4 (medidas chutadas), foco ~80 mm | **Brother LU7176001** (MFC-8890DW), foco ~18 mm |
| Pórtico | 2 colunas 2020 + mãos francesas + chapa | **chapa 3 mm baixa** sobre 4 pilares leves + 6 colunas impressas sob as orelhas |
| Foco | 3 pontos com mola e manípulo | **calços** (arruelas) sob as 6 orelhas da LSU |
| Fim de curso | sensor óptico de garfo | **micro chave de rolete 13 × 6,5** na cabeceira de trás (home em +Y) |
| Registro | esquadro + 2 pinos | só o **esquadro** |
| Itens de compra (BOM) | 45 | 33 |
| Filamento (estimativa) | ~190 g | ~288 g (~320 g com perda) |

**Como é montada:**

- **Fixações:** todos os parafusos são Allen (DIN 912; DIN 7984 onde falta altura). Onde a
  cabeça ou a porca aperta plástico impresso vai uma arruela DIN 125, para espalhar a carga
  e não marcar a peça; os rebaixos são Ø7,6 (M3) e Ø11 (M5). Em chapa de alumínio, na LSU e
  em placas de circuito não há arruela. Os M2 que prendem placas rosqueiam direto no
  plástico (furo Ø1,7).

- **Longarinas** 2020 × 248 em x = ±80. A base apoia nelas, sobre 4 pastilhas adesivas de
  borracha Ø12 × 6 (y = 10 e 238). As longarinas ficam 6 mm acima da bancada.
- **Cabeceiras** impressas (frente e trás): um esqueleto entre as longarinas (15 mm de
  profundidade na frente, 16 mm atrás), com abas de 12 × 32,5 mm que sentam em cima delas e 2 M5
  por aba em porcas T no rasgo de cima (M5 × 12 DIN 912 + arruela DIN 125, num rebaixo
  Ø11 que deixa a cabeça rente; 3,5 mm de parede até as pontas da aba e entre os rebaixos). O porquê da forma está na análise estrutural abaixo. Os furos Ø8 dos varões
  ficam nas cabeceiras: são elas que garantem o paralelismo. Imprima os furos um pouco
  justos e passe uma broca de 8 mm. Cada varão é travado em cada cabeceira por um prisioneiro
  M3x6 (ponta copo) num inserto M3 x 4 no topo, que desce até o varão.
  - A da frente leva o **608ZZ** (lado de dentro). A **micro chave** foi para a de trás (ver abaixo).
    - **Trava do fuso nos dois sentidos:** um anel de trava Ø8 (Ø16 × 9) de cada lado do 608,
      encostado na pista de dentro. O de fora fica num rebaixo Ø18 aberto pela frente (sai 1 mm
      da face) e é apertado por um furo Ø4 que desce do topo. A pista de fora não tem retentor:
      empuxo para a frente vai do anel de dentro → 608 → degrau do alojamento; para trás, só o
      ajuste do 608 no alojamento o segura. O fuso começa 1 mm à frente da cabeceira.
  - A de trás tem a **micro chave**, junto do motor, para os fios não atravessarem a base.
    A chave é a de alavanca de rolete de 13 × 6,5 × 5,8 mm (modelo STEP em
    `cad/vendor/limit_switch_l1.step`). Como a alavanca gira no plano do corpo, ela fica
    **deitada**, num rebaixo aberto em cima e na face de dentro, com a alavanca para a mesa. Só o corpo tem rebaixo: a alavanca fica toda para fora da face, no ar, sem corte próprio:
    - **Posição:** corpo em x = ±26…39, z = 36…41,8, o topo 2,2 mm abaixo do topo da cabeceira
      (`es_top_gap`, as cabeças dos M2 ficam rebaixadas e a mesa passa livre). O rolete fica em
      x ≈ ±40,5 (`es_roller_x`), dentro do bloco do LM8LUU (x = 36…64), e longe do furo do
      varão e dos rebaixos do motor. Rebaixo nos dois lados, chave montada na esquerda.
    - **Fixação:** 2 M2x10 autoatarraxantes de cima, nos furos Ø2,2 da chave (passo 7), em
      pilotos Ø1,6 na cabeceira.
    - **Fios:** os terminais apontam para trás; um canal de 4 mm leva os fios até a face de
      trás, junto do motor.
    - **Acionamento:** o rolete livre sai 5,5 mm da face (`es_stickout`; 5,4 é o mínimo, com
      o corpo rente à face). Os blocos do LM8LUU foram alongados 4 mm só para trás
      (`blk_ext_back`, o mesmo `back_extra` da folga do acoplador) e no fim do curso param a
      2 mm da cabeceira: pressionam o rolete 3,5 mm. A chave aciona com ~1,8 mm, então sobram
      ~1,7 mm de sobrecurso; confira na peça real se a alavanca aguenta essa flexão.
    - **Ressalto:** a banda de cima tem só 8 mm e o rebaixo a cortaria. Por isso, sob o
      rebaixo, um ressalto vai do flanco do bloco do motor até o ombro e desce 3 mm além dos
      pilotos (até z = 27). Embaixo dele fica a janela inclinada, como na frente. Rebaixo e
      ressalto saem de `es_pocket` (`cad/parts/cabeceira.py`) e dos `es_*` (`derivadas()` em `cad/mvp_params.py`).
    - **O home do Y é no fim de trás (lado do motor, +Y).**
  - A de trás tem o **NEMA17** preso na face de trás e o acoplador logo à frente dela: com
    16 mm de cabeceira o eixo de 24 mm passa 8 mm para dentro, e o acoplador (centrado na
    ponta do eixo) avança sobre o curso. Por isso o perfil tem 4 mm a mais atrás
    (`back_extra`): no fim do curso sobram 2 mm entre o suporte da porca e o acoplador. O
    motor fica preso na face de trás
    (4 M3x16 DIN 912 + arruela DIN 125, furação de 31 mm). Os parafusos entram por dentro,
    num rebaixo Ø8 × 5 mm que recebe a arruela e deixa a cabeça embutida (1,5 mm de sobra). O
    base do NEMA17 fica 1 mm acima da face de baixo das longarinas (`motor_lift`), então fuso e
    motor ficam em z = 22,15. O bloco do motor não cresce: fica rente ao topo da cabeceira
    (z 44; a mesa passa 3 mm acima) e à face de baixo das longarinas (z 0), sem ressaltos. A
    parede em volta do rebaixo tem 2,35 mm em cima e 2,65 mm embaixo;
    sob a arruela ficam 11 mm de plástico, o dobro da área de arrancamento dos 5 mm
    anteriores, e sobram 4,5 mm de rosca no motor.

    ![Fixação do motor em corte](fotos_v2/23_motor_arruelas.png)
  - **Sem pés** (`feet=False`, dez/2026): as cabeceiras não descem mais abaixo das
    longarinas. A ponta da longarina fica presa pela aba (2 M5 em porca T) e por uma
    **orelha interna** (`inner_ear`).
    - **A orelha:** 6 mm encostados na face de dentro da longarina, na altura do perfil
      (z 0…20), da cabeceira até a ponta da aba. Um esquadro triangular no canto (de x = 64,
      z = 20 até x = 70, z = 32) une a orelha à aba: as duas formam um L só, como uma
      cantoneira. A face inclinada fica fora do bloco do LM8LUU, que vai até x = 64. Tem 1 M5x12 +
      arruela horizontal numa porca T no rasgo de dentro (`ear_t` = 6 mm de plástico, como as
      abas).
    - **Por que:** cada canto fica preso em dois planos (topo e lado), como uma cantoneira, e
      segura o esquadro da base. Se a base sair do esquadro, a linha de varredura (LSU nos
      pilares das longarinas) deixa de ficar ortogonal ao Y (varões nas cabeceiras).
    - **Folgas:** os blocos do LM8LUU (z ≥ 23) passam por cima. A orelha não pega no varão nem
      na micro chave.
    - **Montagem:** a cabeceira desce por cima das longarinas, já com as porcas T nos rasgos
      de cima e de dentro. A base apoia em 4 pastilhas de borracha Ø12 × 6 coladas sob as longarinas
    (`pad_h`). Nada desce abaixo das longarinas (o NEMA17 fica 1 mm acima da face de baixo),
    então a base toda fica 6 mm acima da bancada. Com `feet=True` voltam os pés
    integrados de 10 mm (apoio sob o perfil + bloco de 10 mm sob o ombro, `foot_block`, com
    pastilhas Ø12 × 2). Sem os pés e sem os ressaltos do bloco do motor, o filamento total cai de ≈ 300 para ≈ 278 g (depois, com as orelhas internas e a quilha de aperto dos blocos, sobe para ≈ 296 g; com os blocos e o suporte da porca enxutos fica em ≈ 284 g).
  - **Impressão:** deite a peça na face plana de fora (frente na face da frente, trás na
    face do motor). Todo o perfil é extrudado nessa direção, então não precisa de suporte, e
    a face do motor sai plana e no esquadro. Use 20% de gyroid e 3 perímetros.
- **Mesa:** chapa de alumínio de 3 mm, 5052 ou 6061 (165 × 160). Com 2 mm o escareado
  ficaria no limite (0,5 mm de furo reto) e amassaria em liga mole sobre 2 blocos impressos com LM8LUU
  (anel redondo em volta do rolamento, aba de 28 mm no topo e quilha de aperto embaixo; 53 mm de comprimento: 49 mm centrados no
  rolamento + 4 mm só para trás, que acionam a micro chave). Os varões ficam em x = ±50, então a mesa sai 32,5 mm em balanço de cada lado.
  - Varões em z = 34, fundo da mesa em z = 47, plano focal em z = 51,6.
  - A mesa passa por cima do motor e das cabeceiras, com 3 mm de folga até a cabeceira de trás
    (topo do NEMA17 em z 43,3, 3,7 mm sob a mesa; `motor_table_clear` = 3 mm mínimo; `blk_above` = 13).
  - A mesa prende em cada bloco com 4 M3x8 em insertos M3 x 5,7 no topo do bloco, em
    x = ±9,5 e y = ±18 (`blk_hole_y`; antes ±15: base mais longa contra o balanço da mesa).
  - **Parafusos da mesa escareados:** todos os 12 parafusos da mesa (blocos e suporte da
    porca) ficam embaixo da placa, então são M3x8 **DIN 7991** sem arruela, em escareado 90°
    Ø6,4 na chapa (furo Ø3,4). A cabeça Ø6 fica 0,2 mm abaixo do topo. O comprimento 8 inclui
    a cabeça, então são 5 mm de rosca no inserto de 5,7. Escareado Ø6,2–6,4 no máximo; na
    montagem aperte de leve, role a mesa de ponta a ponta e só então dê o aperto final (o cone
    centraliza o parafuso; se um forçar, alargue o furo reto dele para Ø3,6).
  - **Blocos do LM8LUU** (`lm8uu_pillow_print`), impressos **em pé**, com a ponta da frente
    (-Y, com o batente) na mesa:
    - **Impressão:** o furo do rolamento fica vertical (redondo, sem suporte), e o batente de
      1,5 mm da ponta da frente imprime plano direto na mesa (sem ponte). O perfil inteiro é
      uma extrusão em Y, então não há balanço; a única mudança ao longo de Y é a ponta da
      sapata de trás, que é uma rampa de 45°. Não há filetes nem chanfro na face da mesa
      (-Y); a boca aberta do furo (+Y) leva um chanfro de 0,6 mm como guia de entrada para o
      rolamento. Os furos horizontais (insertos da mesa e parafusos do aperto) são em gota,
      com a ponta para trás (+Y, o topo da impressão), e não precisam de suporte. Use 3
      perímetros e 20% de gyroid.
    - **Perfil redondo:** em volta do rolamento o corpo é um anel de parede constante de 4 mm
      (Ø23,1, `wall`). Assim ele flexiona por igual quando a fenda fecha e abraça o LM8LUU sem
      ovalizar o furo, e com menos torque nos M3. No perfil quadrado anterior (28 mm de
      largura), os cantos grossos resistiam ao aperto.
    - **Acabamento:** as arestas longas da aba e da quilha têm chanfro de 45° de 1 mm. As
      sapatas terminam para dentro numa rampa de 45° igual nas duas pontas, e os cantos de
      baixo delas têm chanfro de 45° de 3 mm até o anel (sem degraus soltos na vista da ponta).
    - **Enxuto:** a aba tem a largura do bloco (28 mm, `blk_flange_w`): os 4 insertos ficam
      em x = ±9,5, dentro dela, e a aba de 40 mm com chanfros não ajudava a mesa, que é de
      alumínio. A sapata sob a aba (2,5 mm de plástico abaixo dos insertos) só existe nas duas
      pontas, em volta de cada par de insertos. No meio, uma alma de 45° liga o anel à aba;
      sem ela o anel só encostava na aba por um pescoço de ~12 mm, e a rigidez lateral caía
      um terço. A sapata
      de trás desce 2 mm a mais (`pad_back_drop`), porque é nela que o rolete da micro chave
      bate. A quilha desce até 17 mm do eixo (antes 19), com os M3 do aperto mais perto do
      furo (1,5 mm de plástico entre o rebaixo da cabeça e o furo). Cada bloco tem 22,4 cm³
      (≈ 20 g; perfil redondo cheio: 27,8; perfil quadrado: 31,5).
    - **FEM** (CalculiX, PETG E = 2 GPa, topo engastado, 100 N no furo, fenda aberta):
      rigidez vertical 4200 N/mm (redondo cheio: 4130) e lateral 5180 N/mm (redondo cheio:
      5810). Os 11% a menos na lateral vêm da face de cima mais estreita, que no modelo está
      toda engastada. Em uso, a carga é de poucos newtons, ~1 µm de deflexão, bem abaixo da
      folga do LM8LUU e da flexão dos varões de 8 mm.
    - **Aperto, não pressão:** uma fenda de 2 mm (`blk_slit`) corre por baixo do bloco inteiro.
      O furo é Ø15,1, então o LM8LUU entra folgado por +Y até o batente de 1,5 mm. Embaixo, uma
      quilha de duas orelhas de 7 mm desce até 17 mm do eixo (`blk_keel`) e **3 M3x12** (em
      y = -16, 0 e +16) fecham a fenda. Eles ficam a 2 mm acima do fundo do rebaixo da cabeça, e a
      quilha não tem chanfro embaixo: no meio da quilha o piso do rebaixo era de ~1 mm e o chanfro o
      afinava até virar fio. A cabeça fica, com uma arruela DIN 125, num rebaixo Ø7,6
      da orelha de dentro, do lado do fuso, onde a chave Allen alcança. Do outro lado, uma porca
      M3 DIN 934 fica presa num alojamento sextavado (5,8 × 3,3 mm, com um vértice para o topo
      da impressão, então o teto fica a 60° e imprime sem suporte): não gira, e não precisa de
      chave. Aperte os 3 por igual e devagar.
    - **Fenda de 2 mm** (`blk_slit`; antes 1): facilita abrir o anel para o LM8LUU entrar. Com o furo Ø15,1 e o LM8LUU Ø15,0, a fenda fecha só ~0,3 mm
      (π × 0,1) até o rolamento ficar preso. Se o furo sair menor na impressão, sobra fenda para
      abrir. Uma fenda maior só deixaria o anel mais mole quando aberto.
    - **Folgas:** a quilha termina em z = 17, 3 mm abaixo do topo da longarina (z = 20) e longe dela em
      X (a quilha vai até x = ±57,5; a longarina começa em 70). Os blocos param a 2 mm das
      cabeceiras, então a quilha também não encosta nelas.
    - **Batente:** um ressalto de 1,5 mm na ponta da frente.
  - O fuso Tr8 fica em z = 22,15, com uma **porca T8 de flange comum** (latão ou POM, sem mola)
    no suporte impresso. A anti-backlash (~34 mm) não cabe: o curso só tem 2 mm até o
    acoplador atrás e 6 mm até o anel de trava na frente. Exponha sempre no mesmo sentido do
    Y, ou compense a folga no firmware.
  - **Suporte da porca** (`t8_nut_bracket_print`):
    - **Rebaixo da porca:** o flange da porca (Ø22 × 3,5) entra num rebaixo Ø22,6 × 3,5 na face
      da frente e fica faceando com ela, sem nada para fora. O rebaixo também centra a porca no
      furo. Os pilotos dos M3 começam no fundo do rebaixo e têm 10 mm de profundidade: um
      M3x12 rosqueia 8,5 mm no plástico.
    - **Impressão em pé**, com a face de trás (y = 16) na mesa: o rebaixo fica aberto para cima,
      sem ponte, e o fundo dele, onde o flange encosta, sai como uma face de topo plana. O furo
      da porca e os pilotos ficam verticais. Sem filetes: chanfro de 1 mm nas arestas longas do
      topo e de 0,6 mm na face da mesa. Os 4 furos dos insertos são em gota, com a ponta para
      a frente (o topo da impressão).
    - **Forma:** ressalto redondo (R13,3) em volta da porca e alma que alarga de 28 mm até
      ~32,8 mm no topo, com a lateral contínua: a aba de 44 mm com chanfros de 45° foi
      removida, porque os insertos (x = ±11) já ficam dentro do topo, com 3 mm de parede. O
      topo de 32,8 × 16 mm apoia a mesa.
    - **Fixação:** o flange da porca prende por 4 M3x12 rosqueados no plástico (pilotos Ø2,8 em
      Ø16, a partir do fundo do rebaixo). A mesa prende nele por 4 M3x8 escareados em insertos no topo, em
      x = ±11 e em duas fileiras 15 mm afastadas em Y. Para isso o topo é alongado 8 mm para a
      frente (`top_ext`), por cima do flange da porca, com uma rampa de 45° de 1 mm embaixo que
      não tapa as cabeças dos M3 do flange. (Com 4 mm, o piso da janela cortava a rampa e
      deixava uma cunha de parede zero.) O empuxo do fuso age 24,85 mm abaixo da mesa: com
      as fileiras a 7 mm, os parafusos de uma fileira levavam ~3,5× o empuxo; a 15 mm, ~1,7×.
      Numa batida com o motor travado (> 300 N) isso tira os insertos de perto do limite de
      arrancamento. A extensão cresce para o topo da impressão, então imprime sem suporte.
    - **Enxuto:** uma janela vazada de 13 × ~7,9 mm (cantos a 45°) atravessa o suporte em Y
      entre o rebaixo da porca e o topo, no meio (os insertos ficam em x = ±11). O topo sobre
      ela tem 3 mm, e a parede até o rebaixo tem 1,7 mm. Na impressão a janela é vertical e
      sai sem suporte. O ressalto passou de R14 para R13,3 (2 mm de parede em volta do rebaixo).
      O suporte tem 13,4 cm³ (antes 16,4).
    - **Alinhamento:** os furos da mesa para o suporte são oblongos (Ø3,4, ±1 mm em X), com o
      escareado também oblongo (fresa de chanfro 90° no CNC; à mão, fure e escareie as pontas
      e lime entre elas), para
      posicionar a porca no eixo do fuso antes de apertar, já que o fuso é guiado pelo 608 e
      pelo acoplador. Monte com a mesa no meio do curso, aperte e confira que ela corre sem
      pontos duros de ponta a ponta.
  - **Presilhas da placa:** 2 presilhas impressas na borda de trás (x = ±45, fora do monitor
    de potência) cobrem 3 mm da placa e apertam com M3x6 rosqueado na mesa, 3,5 mm atrás da
    borda da placa (rabo de 7 mm: com 5 mm o furo ficava a 0,8 mm da borda). O esquadro dá o
    canto da frente-esquerda.
- **Berço da LSU:** como o foco da Brother fica a só ~18 mm da janela, a LSU fica baixa
  (boca da janela em z = 69,8; ponto mais baixo da carcaça em z = 66,5).
  - **Pilares** impressos (20 × 32 × 61,5) **na lateral de fora** das longarinas, do chão da
    longarina até a chapa: 2 por lado, um na frente (y 74–106) e um atrás (y 189–221). São
    **cascas leves** (~15 g cada, antes 21 g): parede de dentro de 3 mm com os 2 M5 no rasgo de
    fora e uma janela acima da longarina, 2 laterais de 2 mm, tampo de 4 mm e 2 ressaltos Ø11 × 12
    para os insertos M5. Abertos por fora e por baixo (acesso aos M5); imprimir de tampo para baixo.
    Ficam fora da mesa (folga de 7,5 mm), então a mesa de 165 mm passa entre eles sem
    alargar a base.
  - **Chapa do berço** (alumínio 3 mm, 324 × 171, z 61,5–64,5): fica 2 mm abaixo da LSU e
    9,9 mm acima da placa, com um rasgo de 170 × 10 para o feixe. Ela sai ~69 mm para cada lado
    da base, porque a LSU tem ~308 mm de largura com as orelhas.
  - **Colunas** impressas, uma sob cada orelha (6 no total): cilindro Ø12 no eixo do furo da
    orelha, com o topo inclinado 5°, e uma aba Ø18 × 3 na base para assentar na chapa. A LSU
    senta sobre elas inclinada como na impressora (frente para baixo), e o feixe sai na
    vertical. São 3 alturas, de 24,5, 31,5 e 37,2 mm (frente, meio e trás), 2 de cada.
    Cada coluna leva um inserto M3 em cima (orelha, M3x10) e um embaixo (M3x10 vindo por baixo
    da chapa). Imprima em pé, com a aba na mesa, a 40% e 3 perímetros. Elas trocaram os 2
    berços inteiriços e economizaram ~35 g.
  - **Carga da placa:** com a mesa toda à frente (y = 42,5), a frente da placa fica exposta e o
    resto está a ~10 mm sob a chapa. Dá para deslizar a placa contra o esquadro.
- **Curso** 160 mm (42,5 → 202,5). A linha de varredura fica no meio do curso (y = 122,5).
  Com isso a placa inteira passa por ela e o carro nunca sai das cabeceiras.

![Cabeceira da frente, vista de fora: perfil arredondado, janelas e pés](fotos_v2/21_cabeceira_frente.png)

![Cabeceira de trás: raízes das abas e dos pés arredondadas, viga e banda de 8 mm](fotos_v2/22_cabeceira_tras_iso.png)

**Análise estrutural das cabeceiras** (`cad/analise/fem_cabeceiras.py`, CalculiX, PETG E = 2 GPa):

- **Carga que manda:** o empuxo do fuso. Com o NEMA17 travado ou a mesa batendo no fim,
  são 2π·0,4 N·m·η/2 mm ≈ **500 N** (η ≈ 0,4). Em uso normal são 5 a 10 N. O esquadro do
  quadro dobra a peça no mesmo sentido.
- **Como a peça trabalha:** ela é uma viga entre as abas, fletida em Y, onde tem só 15 a 16 mm.
  A rigidez vem da altura de material em cada X (a profundidade em Y fica fixa), não do
  miolo maciço. Por isso o esqueleto tem viga embaixo (12 mm), banda em cima (10 mm), ombros
  nos varões e no encosto da longarina, cubo do 608 (frente) ou bloco do motor (trás), e
  janelas entre eles. A de trás, menos carregada, tem viga e banda de 8 mm. As duas têm o
  mesmo desenho de furos: o cubo da frente é um trapézio (meia largura 16 em cima, 23,5
  embaixo: `hub_r`, `hub_flare`), como o bloco do motor com as rampas. Por isso, dos dois
  lados do centro, ficam janelas altas com o flanco inclinado e, nos ombros, o furo do
  varão em cima e a janela embaixo. As janelas vão do cubo (ou do bloco do motor)
  até o ombro. Na de trás elas param em z = 27, sob o ressalto que segura a micro chave
  deitada no topo; antes uma coluna da altura toda (da chave em pé) as enchia. Na FEM (500 N
  nos rebaixos dos M3 do motor), a de trás foi de 93,3 para 87,7 cm³ (58 g) com 14,2 MPa fora
  do engaste nos dois casos e 0,55 → 0,56 mm. O pico fica na face de dentro, acima da orelha
  interna; a região da janela trabalha a 6 MPa no máximo. Na
  FEM (500 N no 608), a frente fica com 13,2 MPa fora do engaste e do cubo e 0,58 mm, igual à
  versão com a coluna. (Nessas rodadas o pico local, ~30 MPa, ficava no furo-piloto do
  retentor do 608, que foi removido depois.)
- **Acabamento do perfil:** o perfil é arredondado em vez de ter cantos vivos. Os raios
  (`round_edges` em `parts/_util.py`) são:
  - R9,8 no canto aba/ombro, onde ficava o esquadro e onde a FEM dava o pico. Com o R2 do
    topo ele cobre quase todo o degrau de 12 mm, sem faixa reta. O degrau do ombro fica
    7 mm para dentro da face da longarina (`shoulder_in`), para o raio terminar 1,7 mm
    antes do rebaixo do M5;
  - R5 na vertical, onde o pé passa do corpo (na aba ele foi tirado: embolava no R9,8);
  - R5 entre o pé e a viga de baixo;
  - R3 nos cantos de dentro e nas janelas;
  - R2 nas quinas de fora;
  - R2 nas quinas das pontas das abas e dos pés, a parte que passa do corpo (`wing_tip_r`),
    na vertical e no topo. Ficam vivas só as arestas que encostam na longarina;
  - o bloco do motor fica rente em cima e embaixo, sem ressalto. O flanco das janelas ao lado
    dele mantém a inclinação (x 34,5 → 27, `motor_ramp`). Antes ele crescia em rampas de 1:3,
    no lugar de um degrau vivo com raio de 0,45 mm que aparecia como um friso.

  Ficam vivos o encaixe da longarina (o perfil 2020 encosta no canto) e a sola dos pés.
  Como a peça é impressa deitada na face de fora, os raios do perfil ficam no plano da
  mesa e não precisam de suporte. Os das pontas das abas ficam no topo da impressão.
- **Resultado** (500 N; o pico no canto vivo junto do engaste é singularidade e foi
  descartado):

| Peça | Volume | Tensão | Deslocamento | Filamento |
|---|---:|---:|---:|---:|
| Frente, bloco maciço | 124 cm³ | 14,5 MPa | 0,54 mm | 68 g |
| Frente, esqueleto | 89 cm³ | 15,1 MPa | 0,70 mm | 57 g |
| Trás, bloco maciço | 164 cm³ | 9,0 MPa | 0,21 mm | 83 g |
| Trás, esqueleto | 124 cm³ | 6,4 MPa | 0,18 mm | 74 g |
| Frente, esqueleto + pés, aba 30 | — | 11,8 MPa | 0,66 mm | 66 g |
| Trás, esqueleto + pés, aba 30 | — | ≤ 10,6 MPa | 0,19 mm | 82 g |
| Frente, perfil arredondado (R9, raiz R5, pé 10) | — | 11,8 MPa | 0,60 mm | 65 g |
| Trás, perfil arredondado, viga/banda de 8 | — | 6,7 MPa | 0,20 mm | 79 g |
| Frente, 15 mm | — | 13,3 MPa | 0,70 mm | 63 g |
| Trás, 18 mm, rebaixo de 13 mm | — | 9,7 MPa | 0,39 mm | 66 g |
| Trás, 18 mm, rebaixo de 7 mm | — | 12,6 MPa | 0,52 mm | 66 g |
| Trás, 16 mm, rebaixo de 5 mm, bloco do motor +1,5/+1 | — | 14,5 MPa | 0,68 mm | — |
| Frente, 15 mm, aba 32,5, ombro recuado 6 | — | 13,9 MPa | 0,72 mm | — |
| Trás, 16 mm, aba 32,5, ombro recuado 6, bloco do motor +3,5/+1 | — | 12,6 MPa | 0,67 mm | — |

A forma atual (R9,8, ombro recuado 7 mm) não foi recalculada; a mudança é de ~1 mm no degrau.

As duas linhas "+ pés" são a forma de dez/2026, com os pés nos cantos e abas de 30 mm. As duas
últimas são a forma atual. Na frente a tensão não mudou e a peça ficou 10% mais rígida. Na
traseira, que trabalhava com folga, a viga e a banda afinaram e ela perdeu 3 g.

Nas linhas "+ pés", a tensão da frente foi lida a mais de 4 mm do engaste (o pico de 26 MPa
fica no canto vivo entre a aba e o corpo, colado no engaste); a de trás é o máximo bruto, com
o pico incluído. Nas duas últimas, as duas foram lidas a mais de 4 mm do engaste (o pico bruto
colado nele é de 30 e 10 MPa).

- **Profundidade mínima** (varredura de dez/2026, mesmo caso de 500 N, perfil arredondado):

| Frente | Tensão | Desloc. | | Trás | Tensão | Desloc. |
|---:|---:|---:|---|---:|---:|---:|
| 16 | 11,8 MPa | 0,60 mm | | 24 | 6,7 MPa | 0,20 mm |
| **15** | **13,3 MPa** | **0,70 mm** | | 20 | 8,4 MPa | 0,30 mm |
| 14 | 15,1 MPa | 0,84 mm | | **18** | **9,7 MPa** | **0,39 mm** |
| 12 | 20,6 MPa | 1,25 mm | | 16 | 11,4 MPa | 0,52 mm |
| 10 | 29,8 MPa | 2,0 mm | | 14 | 13,8 MPa | 0,72 mm |
| 8 | 72,7 MPa | 4,2 mm | | 12 | 17,4 MPa | 1,06 mm |

  Com fator de segurança ≥ 2 sobre ~40 MPa (folga para a camada), o mínimo é 14 mm nos
  dois lados. Na frente, a partir de 10 mm o pico passa para a parede atrás do 608 (o
  alojamento tem 7 mm). A rigidez não limita: a 10 N a flecha é 1/50 da de 500 N, abaixo de
  25 µm mesmo em 12 mm (1 pixel a 600 dpi = 42 µm). Escolha: **15 / 16 mm** (trás com o perfil 4 mm mais longo; fator de segurança ~2,8).
- **Leitura:** a tensão fica perto de 15 MPa no pior caso. O PETG impresso aguenta 35 a
  45 MPa no plano das camadas, então o fator de segurança é de cerca de 2,5. Em uso normal
  (10 N) a frente cede menos de 0,02 mm.
- **Economia:** o volume caiu cerca de 27%, mas o filamento só 15% (151 → 131 g). Paredes
  novas em volta das janelas comem parte do ganho, porque o fatiador já deixava o miolo oco.
  Esvaziar mais que isso só troca preenchimento por parede.
- **Para refazer:** rode `gen_mvp.py` e depois `fem_cabeceiras.py`, e resolva as duas
  análises. A malha usa 2ª ordem com nós intermediários retos, para evitar jacobiano
  negativo no CalculiX.

**Largura de 150 mm** (`scan_len`, `board_x`): a linha usa os 150 mm centrais dos ~216 mm da
LSU. As bordas da f-theta são menos lineares e, a 405 nm, o ponto lá deve ser pior; a
calibração de linearidade (LUT) corrige a distorção, e se a borda ficar ruim basta baixar
`scan_len` e `board_x` e regenerar. O tempo de exposição não cai: ele depende do número de linhas (Y = 150 mm,
igual à v1), não da largura.

**Pontos fracos conhecidos (aceitos para o MVP):**

1. **Medidas da LSU** saíram de uma figura do manual (±15%) e a largura e as orelhas são
   estimadas. Meça a peça (lista em 6.5) antes de imprimir as colunas e furar a chapa.
2. **Foco por calço** não tem ajuste fino: é preciso iterar com arruelas de 0,5/1 mm e
   imprimir um padrão de teste. Calço nominal de 2 mm por orelha (`lsu_shim`), então dá para
   descer 2 mm e subir quanto quiser. Se a 405 nm o foco cair longe disso, mude `lsu_focus` e
   regenere (a chapa, os pilares e as colunas acompanham).
3. **O 608 precisa de trava nos dois sentidos** do empuxo. **Feito:** anéis de trava dos
   dois lados da pista de dentro; a pista de fora só encosta no degrau do alojamento (sem
   retentor, ver cabeceira da frente). O fuso precisa da ponta lisa de Ø8 por uns 20 mm (tornear) ou o 608 e os anéis
   vão direto na rosca.
4. **Paralelismo dos varões** depende da impressão das cabeceiras. Imprima as duas na mesma
   orientação e confira a mesa rolando livre antes de apertar.
5. A **micro chave** repete na ordem de ±0,05 mm. Basta para o MVP, já que o registro é
   feito pelo esquadro dentro da mesma sessão.

### 6.5 LSU Brother LU7176001 (MFC-8890DW)

`cad/parts/lsu_brother.py`. A mesma unidade serve HL-5340D/5350DN/5370DW, DCP-8080DN/8085DN
e MFC-8480DN/8690DW. Fonte: *Service Manual* da família MFC-8890DW (SM-FAX105): Fig. 2-24
(corte do caminho óptico), Fig. 4-22 e 5-164 (remoção) e a tabela de torques.
Cópia local: [`referencias/brother_MFC-8890DW_service_manual_SM-FAX105.pdf`](referencias/brother_MFC-8890DW_service_manual_SM-FAX105.pdf)
(519 páginas; a Fig. 2-24 fica na página 65 do PDF).

![Fig. 2-24 do manual: caminho óptico da LU7176001](referencias/brother_LU7176001_fig2-24_caminho_optico.png)

**Do manual (confiável):**

- 1 feixe, 1 polígono, 770–810 nm, 5 mW máx., classe 3B, 1200 dpi.
- Caminho dobrado: diodo + lente CO (com fenda) → **polígono** (perto da frente, logo
  acima da janela) → **lente 1** → **espelho do fundo** → **lente 2** → **espelho final**
  (frente, embaixo) → **janela** → cilindro.
- A carcaça fica **inclinada ~5°** na impressora (frente para baixo) e o feixe sai na vertical.
  O modelo e o berço repetem isso.
- Presa por **6 Taptite cup S M3x6** (0,7 N·m). Saem 2 flat cables (motor do polígono e LD)
  pela ponta do lado da placa principal, passando por um núcleo de ferrite.

**Medido na Fig. 2-24** (escala pelo cilindro OPC Ø30 ≈ 5,2 px/mm, erro de ~±15%). Coordenadas
ao longo da tampa (y, a partir da boca da janela) e perpendiculares a ela (z, a partir da tampa):

| Ponto | y (mm) | z (mm) |
|---|---:|---:|
| Tampa: frente / fundo | −48,6 / 123,8 | 0 |
| Polígono | 2,1 | −7,3 |
| Lente 1 / lente 2 | 59,3 / 68,7 | −9,4 / −19,3 |
| Espelho do fundo | 108,0 | −10,8 |
| Espelho final | −3,6 (modelo: 1,2) | −33,3 |
| Boca da janela | 0 | −47,3 |
| Foco (topo do cilindro) | −1,6 | −65,5 |

- **Profundidade** ~175 mm. A carcaça é uma cunha: ~49 mm de altura na frente e ~20 mm atrás.
- **Foco a ~18 mm da boca da janela** (`lsu_focus` = 18,2). É isso que deixa a LSU baixa. No
  modelo o espelho final foi deslocado 4,8 mm para o feixe passar exatamente pela boca (o erro
  de leitura da figura é desse tamanho).
- **Mover o espelho final muda a distância do foco** (`lsu_fm_shift`, em `lsu_brother.optica`).
  As lentes f-θ fixam o comprimento entre o espelho do fundo e o plano focal, e os espelhos só
  dobram esse caminho. Se o espelho final deslizar Δ ao longo do feixe que chega a ele
  (+ = para o fundo), o foco desce ~0,7·Δ em relação à LSU e a boca e a linha de varredura
  recuam ~Δ (com +10 mm, o foco fica a 26,1 mm da boca). Já em +10 mm o espelho final bate na
  plataforma do driver do 405 nm, que é o limite para trás. A janela da caixa acompanha a boca, e o modelo reposiciona a LSU para o foco
  continuar no topo da placa. A faixa útil é limitada pelo leque da lente 2 e pela parede da
  frente.

**Estimado (não aparece no manual):** largura do corpo 280 mm (+14 mm de orelha de cada lado),
3 orelhas por ponta num plano paralelo à tampa (z = −20, y = −40 / 40 / 105), polígono de
6 faces Ø22, posição do diodo (ver 6.5.1), e a varredura centrada na carcaça. A caixa de
reposição mede 363 × 234 × 135 mm, o que bate com ~300 mm de largura.

**Medir na peça antes de imprimir as colunas:**

1. Largura total e largura do corpo (sem orelhas).
2. Posição de cada orelha/furo: X a partir do centro da janela, Y a partir da janela, e a
   altura em relação à tampa.
3. Profundidade e as duas alturas da cunha (frente e fundo).
4. Posição da janela em X (o centro da varredura está no meio?) e em Y (distância até a frente).
5. Foco real: ligar o laser original (780 nm, *cuidado: invisível, classe 3B*) e achar a
   linha mais fina num papel/cartão IR, medindo da boca da janela. Depois repetir com o
   405 nm, já com o colimador refocado.

**A 405 nm:** sai o bloco LD + lente CO de 780 nm inteiro e entra o conjunto da seção
seguinte. A f-theta plástica muda o foco com o comprimento de onda. Por isso o foco é ajustado
por calço e o `lsu_focus` é um parâmetro.

#### 6.5.1 Adaptação do diodo 405 nm

> **Histórico.** Esta seção descreve a versão dentro da carcaça original. Hoje o laser fica num carro
> ajustável sobre a base óptica, apontado direto para o polígono: ver a
> [SPEC-0011](specs/0011-motor-do-poligono-e-laser-apoiados-na-base-optica.md).

Arquivo próprio: [`cad/parts/ld405.py`](../cad/parts/ld405.py). `parts()` gera todas as peças
(mecânica, fixadores e elétrica) e os furos a fazer na carcaça; `beam()` dá o feixe até o
polígono; os parâmetros ficam em `LD`. A `lsu_brother.brother_parts()` chama esse arquivo,
fura a carcaça e inclina tudo junto com a LSU. Os fixadores são modelados com as medidas de
norma, e as roscas no diâmetro nominal.

![Conjunto do diodo 405 nm dentro da LSU (tampa oculta, carcaça transparente)](fotos_v2/10_diodo405_iso.png)

![Vista explodida: pedestal, insertos, molas, carro, sela, fenda, módulo, diodo e driver](fotos_v2/13_diodo405_explodida.png)

![Vista pela ponta +X: molas entre o carro e o pedestal, porca sob o piso, driver na plataforma](fotos_v2/11_diodo405_corte_lateral.png)

![Vista de cima: fios do diodo até o J1 e cabo do driver saindo pelo passa-fio da parede +X](fotos_v2/14_diodo405_topo.png)

**Três restrições definem a forma:**

1. **A tampa está perto.** O feixe corre no plano do polígono, só ~7,3 mm abaixo da tampa. Um
   dissipador redondo comercial não cabe em volta do módulo Ø12. Por isso o dissipador é uma
   **sela** de alumínio que envolve o módulo por baixo e pelos lados, até 4 mm acima do eixo,
   e deixa 1 mm até a tampa.
2. **O leque passa por baixo.** O leque que desce do espelho do fundo até o espelho final, e
   o próprio espelho final, ocupam a largura útil da varredura embaixo do diodo. O pedestal só
   desce até o piso **na ponta +X**, de x = 106 até 135 (a parede interna fica em 137,5). O
   carro avança em balanço por cima do leque, com uma nervura de 2,5 mm por baixo, a 3,5 mm do
   espelho final.
3. **A janela está no piso.** O rasgo da janela vai até x = ±115. Sobre ele, o pedestal vira
   uma ponte, e os 2 parafusos do piso ficam além dele (x = 120 e 130).

O driver fica **dentro** da LSU, numa plataforma do próprio pedestal, atrás (+Y) do carro. Os
fios até o diodo têm ~5 cm, o que é bom para modular em MHz. O cabo de saída passa por um
passa-fio na parede +X, onde saía o flat cable do LD original. Isso substitui o "driver fora
da LSU" da versão anterior: atrás do carro há espaço livre, fora dos leques e das lentes.

**Lista de peças** (tudo está na BOM, [`bom_v2.md`](bom_v2.md); links de compra da óptica,
dos óculos e da medição em [`compras_otica.md`](compras_otica.md)):

| Grupo | Peça | Qtd | Observação |
|---|---|---:|---|
| Óptica | Diodo 405 nm TO-18 Ø5,6 (`LSU_Laser405`) | 1 | já disponível; prensado no fundo do módulo; pino do PD cortado |
| | Carcaça de módulo Ø12 × 30 com célula M9 × 0,5 e lente de vidro 405 nm | 1 | comprar **sem** diodo; a célula rosqueada ajusta a colimação |
| | Fenda 1 × 5 mm em chapa de 0,5 mm (22 × 18) | 1+ | trocável; fazer várias larguras |
| Usinado | Sela de alumínio 36 × 22 × 16 | 1 | 6061; Ø12 H7 passante; M3 de lado; 2× M3 × 7 embaixo; 2× M2 × 5 na frente; chanfros 0,5 |
| Impresso | Carro de mira 49 × 40 × 4, com nervura | 1 | PETG |
| | Pedestal + plataforma do driver 29 × 84 × 36 | 1 | PETG; 3 bolsos de mola, 3 insertos, 2 oblongos, 4 bossas |
| Fixação | M2 × 4 DIN 912 | 2 | fenda → sela |
| | Sem-cabeça M3 × 4 com ponta de nylon | 1 | trava o módulo e deixa girar |
| | M3 × 8 DIN 7984 (cabeça baixa) + arruela DIN 125 | 2 + 2 | carro → sela, por baixo (rebaixo Ø7,6 × 2,7) |
| | M3 × 16 DIN 912 + arruela DIN 125 | 3 + 3 | pontos de mira |
| | Mola de compressão Ø5 × 8, fio 0,5 | 3 | no bolso de 3 mm + vão de 3 mm (pré-carga de 2 mm) |
| | Inserto M3 × 5,7 de calor (furo Ø4,0) | 3 | no pedestal |
| | M3 × 10 DIN 912 + 2 arruelas + porca fina DIN 439 | 2 + 4 + 2 | pedestal → piso; porca por baixo, 2,5 mm acima da chapa do berço |
| | M2 × 6 DIN 912 | 4 | placa do driver → bossas (rosqueia no plástico, piloto Ø1,7) |
| | Passa-fio de borracha para furo Ø6 | 1 | parede +X |
| Elétrica | Placa do driver 26,5 × 40 (projeto próprio) | 1 | corrente constante + modulação; esquemático a definir (seção 5) |
| | Componentes indicativos: MOSFET DPAK, amp. op. SOIC-8, shunt 2512, eletrolítico Ø6,3, trimpot 3296W | 1 | reserva de espaço; definir no esquemático |
| | JST-PH 2 vias vertical (J1, diodo) e JST-XH 4 vias lateral (J2, entrada) | 1 + 1 | + terminais crimpáveis |
| | Fio de silicone 26 AWG vermelho/preto, ~15 cm | 1 | pinos → J1 |
| | Termo-retrátil Ø1,5 | 2 | emendas nos pinos |
| | Cabo de 4 vias blindado (alimentação, GND, EN, MOD) | 1 | driver → eletrônica principal |
| | Pasta térmica | — | módulo → sela |

**Furos na carcaça da LSU** (já modelados): 2 de Ø3,4 no piso, em x = 120 e 130, e 1 de Ø6 na
parede +X para o passa-fio. Furar os do piso **depois** de posicionar o pedestal na peça real:
os oblongos dão ±2 mm em Y.

**Sequência de montagem:**

1. Prensar o diodo no fundo do módulo (com os pinos em curto, por ESD). Soldar os fios no LD+
   e no LD−, pôr o termo-retrátil e cortar o pino do PD.
2. Pasta térmica no módulo. Encaixar na sela e travar com o sem-cabeça, sem apertar demais
   (o nylon só segura). Prender a fenda com os 2 M2.
3. Prender a sela no carro por baixo com os 2 M3 × 8 de cabeça baixa.
4. Pôr os 3 insertos no pedestal com o ferro de solda. Prender o pedestal no piso (M3 × 10,
   arruelas e porca fina por baixo) **antes** do carro, porque ele cobre os parafusos.
5. Prender a placa do driver nas bossas e passar o cabo de saída pelo passa-fio.
6. Molas nos bolsos, carro por cima, e os 3 M3 × 16 com arruela. Ligar o J1.

**Ajustes:**

- **Colimação / foco do feixe:** girar a célula da lente (M9 × 0,5) com a chave nos 2 rasgos.
- **Orientação da elipse:** soltar o sem-cabeça e girar o módulo no próprio eixo. O eixo
  rápido fica vertical, alinhado à fenda.
- **Mira na face do polígono** (altura e inclinação): os 3 M3 × 16 em L. O de trás de −Y é o
  pivô; o da frente ajusta a inclinação e o de trás de +Y ajusta o rolamento. As molas fazem o
  contra-ponto.
- **Posição em Y** (onde o feixe bate na face): oblongos de ±2 mm do pedestal.

**Checagem:** `cad/checar.sh` tem a seção *Diodo 405 nm*, que verifica:

- 28 objetos (51 sólidos), entre peças, ferragens, fios e conectores, sem interferência entre
  si nem com a carcaça, a tampa, a óptica, a janela e o berço (insertos e autoatarraxantes no
  plástico são permitidos);
- folga ≥ 0,5 mm até a tampa;
- folga ≥ 3 mm até os leques e o espelho final;
- folga ≥ 0,5 mm entre a porca sob o piso e a chapa do berço (hoje 2,5 mm);
- feixe livre até o polígono.

**Em aberto (medir na peça):**

- Posição real do bloco LD original: X, Y, altura e se o feixe é mesmo paralelo a X. A Fig. 2-24
  só mostra a vista de cima de forma esquemática, e `ld_x`/`ld_off` são estimados.
- Folga real entre a tampa e o plano do feixe, e se há nervuras na tampa sobre o diodo e o driver.
- Se existe uma lente cilíndrica depois da CO lens, que precisaria ser mantida ou trocada.
- Se o sensor BD tem filtro de IR, o que pode fazer ele não enxergar 405 nm.
- Espaço livre no piso na ponta +X (ressaltos, parafusos) e espessura do piso.
- Comprimento real da célula e da lente da carcaça comprada (o modelo usa célula de 20 mm,
  lente Ø6 e f ≈ 4 mm).
- Dissipação do driver dentro da LSU fechada (estimar quando houver esquemático).

#### 6.5.2 Monitor de potência fixo (BPW34 sob o berço)

Mede a potência **durante** a exposição, sem tirar a placa (`cad/parts/beam_monitor.py`,
grupo do berço). A LSU varre ~216 mm, mas a placa usa só os 150 mm do centro, e o rasgo do
berço deixa o feixe passar até X ≈ ±90 no foco. Nessa sobra, do lado +X, um BPW34 fica virado
para cima num bloco impresso (5 g) preso por baixo da chapa do berço com 4 M3 × 8, rosqueados
na própria chapa (furo Ø2,5 + macho M3), com a cabeça num rebaixo Ø6,4 sem arruela. O bloco
vai de x = 76,5 a 109,5 e tem 31 mm em Y; os parafusos ficam em y = ±11, fora da placa embutida
e a ≥ 1,2 mm de todas as faces (com Ø7,6 e o bloco de 24 mm os rebaixos furavam as laterais). A mesa passa por baixo, com 3 mm de folga.

![Monitor fixo sob a chapa do berço (chapa transparente): raio até o sensor e leque da placa](fotos_v2/18_monitor_iso.png)

![Por baixo: placa do TIA embutida, terminais do BPW34 e saída do cabo](fotos_v2/19_monitor_baixo.png)

![Corte no plano da varredura: raio inclinado até o sensor, difusor, MCP6022 e cabo](fotos_v2/20_monitor_corte.png)

**Geometria:**

- A face do sensor fica em x = 81, 7,9 mm acima do foco, o que equivale a X = 82–85 no plano
  focal. Fora da placa (75) e longe da borda da varredura (~108).
- Os raios para a placa (|X| ≤ 75) passam a 1,8 mm da face interna do bloco, então o monitor
  não faz sombra na placa.
- Um difusor de PTFE de 6 × 6 × 1 mm fica apoiado no sensor. Acima dele há uma janela aberta
  para −X, porque o feixe chega inclinado (~18°) depois da f-theta.

**Eletrônica:** a leitura não é por multímetro, porque o ponto cruza o sensor em poucos µs.

- Uma plaquinha perfurada de 17 × 17 mm fica embutida por baixo do bloco (2 M2 × 6 DIN 912
  rosqueados no plástico) e leva um MCP6022: uma metade faz a transimpedância (BPW34 sem polarização, Rf
  10–47 kΩ, Cf para alargar o pulso) e a outra faz o filtro e o buffer.
- O cabo blindado de 3 vias vai ao Pico: 3V3, GND e a saída para o ADC.

**Firmware:**

- A cada linha (ou a cada N linhas), o firmware acende o laser só na janela em que o ponto
  passa pelo sensor. O instante vem do BD, como o resto da linha.
- O ADC amostra o pulso e soma as amostras. Como a velocidade do ponto é constante, a área do
  pulso é proporcional à potência.
- Com isso dá para registrar a potência do trabalho inteiro, compensar a corrente quando o
  diodo envelhecer e abortar se a potência cair.
- Fora dessa janela e da placa o laser continua apagado.

**Calibração:** a leitura é relativa (não sai em mW). A primeira leitura com o diodo novo vira
a referência para o resto da vida dele. Para ter mW absoluto, comparar uma vez com um medidor
de potência emprestado.

**Curva P × I (4.0):** com o polígono girando, varrer a corrente do driver e anotar a leitura
do monitor em cada passo.

**Limites:**

- Só vê a ponta +X da linha: não mede a uniformidade ao longo de X. Para isso, expor uma placa
  de teste com faixas de tempo e comparar o resultado no centro e nas bordas.
- Fica na borda da f-theta, a parte menos linear. Para potência isso não importa.
- Se a borda real da LSU ficar ruim ou cortada, mexer em `x_c` (o check avisa se sair da
  sobra da varredura).

**Checagem:** a seção *Monitor de potência fixo* de `cad/checar.sh` confere:

- a folga até o leque da placa;
- o feixe livre até o sensor (bloco e chapa);
- a folga até o topo da mesa;
- a posição equivalente no plano focal.

**BOM:** bloco impresso, BPW34,
difusor de PTFE de 6 × 6 × 1 mm, placa perfurada, MCP6022, resistores e capacitores, cabo
blindado de 3 vias, 4 M3 × 8 + arruelas e 2 M2 × 6 DIN 912.

#### 6.5.3 Medidor de foco: dois ponteiros vermelhos convergentes

Confere a altura da placa sem acender o 405 (`cad/parts/focus_pointer.py`, grupo do berço,
`P["focus_ptr"]`). Dois módulos laser de 650 nm e 5 mW, Ø6 × 10,5 mm (ponto), inclinados a ±45°
no plano XZ, miram o mesmo ponto no topo da placa quando ela está no foco:

- **Placa no foco:** aparece um ponto só.
- **Fora do foco:** aparecem dois pontos, separados em X por 2·Δz (0,1 mm de erro vira 0,2 mm).
- Não precisa de referência, e 650 nm não sensibiliza o dry film.

**Onde fica:** sob a LSU, com o ponto em y = 167. Sob a janela sobram só ~10 mm até a placa,
porque a LSU foca a 18 mm dela, mas o fundo da carcaça sobe para trás. A parte de cima do bloco
passa por uma janela da chapa do berço, com o topo inclinado para trás junto com o fundo da
carcaça (1,6 mm de folga). A parte de baixo, mais larga, encosta por baixo da chapa
e segue para trás numa lingueta, presa por 2 M3 × 6 rosqueados na chapa. O bloco entra por
baixo, com a mesa recuada. Como a mesa é plana e corre nos varões, a altura do topo da placa
ali é a mesma que sob a linha de varredura.

**Leitura:** pela frente da máquina, rente à mesa, pelo vão entre a chapa e a placa. A
separação em X fica de frente para quem olha. Um desvio em Y, como o da lente torta de um módulo
barato, quase não aparece de frente, por isso a mira não corrige Y.

![Medidor de foco sob a LSU](fotos_v2/24_medidor_foco_iso.png)

![De frente: os dois feixes convergem no topo da placa](fotos_v2/25_medidor_foco_frente.png)

**Mira (só a altura do cruzamento):**

- O módulo da esquerda é a referência, colado com epóxi num furo do bloco.
- O da direita é colado num **balancim** impresso, que gira num pino M3 × 18 (eixo Y, acima do
  módulo, rosca num inserto na face de trás do bloco).
- O braço do balancim desce até o vão entre a chapa e a placa (z ≈ 58). Ali, um M3 × 12
  horizontal, num inserto da face direita do bloco, empurra o braço para −X. Uma mola Ø5 × 8,
  em pé num assento em cima da luva do módulo, num bolso que sobe no bloco, empurra a luva para
  baixo e mantém o braço encostado no parafuso.
- Por esse vão, pelo lado direito da máquina, uma chave Allen 2,5 longa (~150 mm) alcança a
  cabeça com a placa no lugar. Dá para ajustar olhando os pontos.
- Alavanca de 9,7 mm: uma volta do M3 move o cruzamento ~1,1 mm em altura. O bolso deixa o
  balancim girar ±5°, o que dá ±1,8 mm.

O esboço anterior tinha 2 parafusos de mira por módulo, a 90°, contra um O-ring. Nenhum deles
tinha acesso com a máquina montada: batiam na chapa do berço, na carcaça da LSU ou na mesa.

**Fiação:** os fios saem por trás de cada módulo, num vão atrás dele, e descem por um canal no
bloco até a lingueta. Dali, o cabo de 2 vias segue para trás, sob a chapa. Os dois módulos
puxam ~50 mA juntos: um pino do Pico não basta, use um transistor ou uma chave.

**Calibração (depois dos calços da LSU):**

1. Ache a altura de melhor foco com a escala de exposição.
2. Ponha uma placa nessa altura.
3. Gire o M3 de ajuste até os pontos se juntarem.

Daí em diante, os pontos se juntando confirmam a espessura da placa ou do calço. Correndo a
mesa em Y, eles também mostram se a mesa está paralela.

**Limites:** mede só num ponto (x = 0) e não acompanha mudanças nos calços da LSU. Depois de
mexer nos calços, recalibre.

**Checagens** (`check_focus_ptr`): feixes livres, convergência no plano focal, faixa da mesa
com a placa sob o ponto, folga até a mesa, giro livre do balancim, sensibilidade e faixa do
ajuste, acesso da chave pela direita e visada pela frente.

## 7. Software

**Pipeline:** KiCad → Gerber → rasterização em Python (bitmap ~1000 dpi) →
streaming linha a linha por USB → firmware sincroniza cada linha com o BD.

**Calibrações:**

1. **Atraso por face** do polígono (timestamps do BD, à la Hexastorm).
2. **Linearidade X** — LUT de timing de pixel para corrigir a f-theta em 405 nm.
3. **Inclinação Y** (skew) entre mesa e linha de varredura.
4. **Dose** — escala de exposição no dry film.

---

## 8. Fases de desenvolvimento

1. Obter a LSU, identificar pinagem, girar o motor com o Pico e ler o BD.
2. Trocar o diodo, focar e medir o ponto (alvo: **papel fosforescente** — barato e
   ótimo para 405 nm).
3. Driver de laser rápido (MHz).
4. Firmware: sync + pixel clock via PIO; padrões de teste no papel fosforescente.
5. Mesa Y.
6. Pipeline Gerber + calibrações.
7. Testes em dry film com escala de exposição.

---

## 9. Segurança

- 405 nm ≥ 100 mW é **classe 3B**: reflexo difuso já é perigoso.
- Óculos OD4+ @ 405 nm sempre que a caixa estiver aberta com laser energizado.
- Interlock por hardware; laser desligado por padrão no boot do firmware.

---

## 10. Perguntas em aberto

- [x] Diodo: TO18 405 nm 150 mW genérico (ver 4.0) — falta medir curva P×I e pinagem
- [x] Impressora laser doadora: Brother MFC-8890DW, LSU LU7176001 (ver 6.5). Falta medir a peça e achar a pinagem do motor do polígono
- [x] Área útil: 150 × 150 mm
- [x] Impressora 3D disponível → suportes, carcaça e mesa impressos
- [ ] Dry film escolhido (marca, sensibilidade espectral)?
- [x] Instrumento para medir potência: monitor fixo com BPW34 sob o berço, lido pelo Pico (6.5.2); medida relativa

---

## 11. Referências

- [LDGraphy — hzeller](https://github.com/hzeller/ldgraphy) · [design.md](https://github.com/hzeller/ldgraphy/blob/master/design.md)
- [LDGraphy — versão barata (robertodtg)](https://github.com/robertodtg/ldgraphy)
- [Hexastorm — prism laser scanner](https://hackaday.io/project/21933-prism-laser-scanner)
- [PCBLaserMkII — terjeio](https://github.com/terjeio/PCBLaserMkII)
- [PCB exposer com diodo Blu-ray](https://www.hackaday.io/project/26216-pcb-exposer)
- [OPAL — controlador galvo XY2-100](https://github.com/opengalvo/OPAL) (referência da opção B)
- Service Manual Brother MFC-8890DW e família (SM-FAX105): cópia em
  `docs/referencias/`, [original no archive.org](https://archive.org/download/manualsonline-id-c9137d48-f3d1-4e93-a8c7-8fb1baa8b1bf/c9137d48-f3d1-4e93-a8c7-8fb1baa8b1bf.pdf)
- [UC2 galvo add-on](https://openuc2.github.io/archive/galvo-addon/reference) (referência da opção B)
