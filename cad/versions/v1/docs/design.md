# PCB Laser — Documento de Design

> Rascunho inicial · 2026-12-01 · status: **em discussão**

Exposição direta de fotorresiste (dry film) para fabricação caseira de PCB, usando
um diodo laser 405 nm (TO18) e varredura por **espelho poligonal + mesa linear**.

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

- Arquivo: `cad/main.FCStd`, gerado por `cad/gen_prototype.py` (editar o dicionário
  `P` e rodar de novo no FreeCAD; planilhas `Params` e `BOM` no documento).
- Lista de materiais: `cad/bom.py` classifica as peças do modelo por nome, soma as
  ferragens não modeladas (planilha `BOM_Extra`) e gera `docs/bom.md` (totais de
  compra, detalhe por uso, plano de corte do 2020), `cad/bom.csv` e
  `cad/bom_totais.csv`. Roda sozinho no FreeCAD ou com
  `FreeCAD_*.AppImage freecadcmd cad/bom.py`.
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
| 4 | Base direto sobre a bancada; cabeças dos M5 por baixo | vibração da bancada passa direto; base não assenta | **Feito:** 4 pés de borracha Ø20×10 (`feet`) |
| 5 | Wobble/folga do fuso vai direto para a mesa | banding periódico (passo de 2 mm) e erro na ida e volta | **BOM:** porca T8 anti-backlash; suporte com folga radial (desacoplar o wobble). Falta modelar |
| 6 | Sem ajuste de foco/nivelamento da LSU | foco a 405 nm é desconhecido; linha precisa ficar paralela à mesa | **Feito:** berço de alumínio 4 mm sobre 3 pontos (`lsu_level`): M4x35 escareado + mola Ø8 + porca serrilhada por baixo da chapa e contra-porca autotravante. Vão nominal 10 mm, foco ±5 mm. 2 pontos atrás (x ±80) acertam o foco ao longo da linha; 1 na frente, no centro, acerta a inclinação em Y. A chapa da LSU desceu 14 mm (coluna 123,6 → 109,6; 2020 = 1155,2 mm) |
| 7 | Sem fim de curso em Y | sem referência repetível (multipassada, dupla face) | **Feito:** chave óptica de fenda (TCST2103) num suporte impresso na travessa da frente (x = −35,5, entre o KP08 e o SK8; M5 + porca T) e bandeira impressa sob a mesa (M3). Home na frente: no início do curso a bandeira está na fenda (`endstop`) |
| 8 | Sem referência para a placa na mesa | registro da placa / dupla face | **Feito:** esquadro impresso no canto frente-esquerda (1,4 mm, abaixo da superfície da placa: não faz sombra; 2× M3 escareado) + 2 pinos Ø3 em X = 0, a 5 mm da frente e de trás (`registration`). Dupla face: virar a placa em torno do eixo Y; os furos Ø3 caem nos mesmos pinos |
| 9 | 405 nm exposto | segurança (olhos) e luz parasita | **Pendente:** carenagem opaca (tampa basculante + interlock no laser) |

Ver o efeito de cada reforço: os parâmetros acima voltam ao estado anterior se forem `False`.

### 6.3 LSU de exemplo (modelo típico)

`cad/parts/lsu.py` modela uma LSU **típica** de laser A4 monocromática compacta (classe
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
- [ ] Impressora laser doadora — usuário vai conseguir uma (ver critérios na seção 2)
- [x] Área útil: 150 × 150 mm
- [x] Impressora 3D disponível → suportes, carcaça e mesa impressos
- [ ] Dry film escolhido (marca, sensibilidade espectral)?
- [ ] Instrumento para medir potência (medidor de potência laser ou fotodiodo calibrado)?

---

## 11. Referências

- [LDGraphy — hzeller](https://github.com/hzeller/ldgraphy) · [design.md](https://github.com/hzeller/ldgraphy/blob/master/design.md)
- [LDGraphy — versão barata (robertodtg)](https://github.com/robertodtg/ldgraphy)
- [Hexastorm — prism laser scanner](https://hackaday.io/project/21933-prism-laser-scanner)
- [PCBLaserMkII — terjeio](https://github.com/terjeio/PCBLaserMkII)
- [PCB exposer com diodo Blu-ray](https://www.hackaday.io/project/26216-pcb-exposer)
- [OPAL — controlador galvo XY2-100](https://github.com/opengalvo/OPAL) (referência da opção B)
- [UC2 galvo add-on](https://openuc2.github.io/archive/galvo-addon/reference) (referência da opção B)
