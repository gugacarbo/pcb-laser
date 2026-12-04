# Relatório das checagens do modelo

Gerado por `cad/checks.py` em 2026-12-04 00:59, a partir de `cad/mvp.FCStd`. Não edite: ele é refeito a cada `cad/checar.sh`.

Resultado: **FALHOU**: 2 erro(s), 0 aviso(s)

## Problemas

- ❌ **Colisões**: fixas: FocusPtr_Grub_M3x8_DIN916 x LSU_Cradle = 1.12 mm³
- ❌ **Medidor de foco (2 ponteiros 650 nm)**: pontos convergem a z = 51.32 (plano focal 51.60, Δ -0.28)

## Peças

- ✅ todas as formas válidas
- ✅ 17 peças impressas, 22 sólidos, cabem em 220×220×250

## Colisões

- ❌ fixas: FocusPtr_Grub_M3x8_DIN916 x LSU_Cradle = 1.12 mm³
- ✅ mesa móvel sem interferência em 9 posições (-75 → +85)

## Folgas

- ✅ LM8LUU_Block_L_print x End_Front_print: 2.00 mm (dy=-75)
- ✅ LM8LUU_Block_R_print x End_Front_print: 2.00 mm (dy=-75)
- ✅ LM8LUU_Block_L_print x End_Back_print: 2.00 mm (dy=+85)
- ✅ LM8LUU_Block_R_print x End_Back_print: 2.00 mm (dy=+85)
- ✅ NutBracket_print x Coupler_5x8: 2.00 mm (dy=+85)
- ✅ PCB_Board x BeamMon_Block_print: 2.05 mm (dy=-75)
- ✅ NutBracket_print x LeadScrew_Tr8_core: 2.45 mm (dy=+5)
- ✅ LSU acima da chapa do berço: 2.00 mm
- ✅ coluna esquerda x carcaça: 2.00 mm
- ✅ coluna direita x carcaça: 2.00 mm
- ✅ pilares x carcaça: 5.00 mm
- ✅ medidor de foco x fundo da carcaça: 2.37 mm
- ✅ módulos 650 nm x fundo da carcaça: 8.02 mm
- ✅ 6 calços encostados nas orelhas

## Diodo 405 nm (dentro da LSU)

- ✅ 29 objetos (53 sólidos) sem interferência entre si nem com carcaça, tampa, óptica e berço
- ✅ folga até a tampa: 1.00 mm (LSU_LD405_Slit)
- ✅ porcas sob o piso x chapa do berço: 2.53 mm
- ✅ folga até leques/espelho final: 3.52 mm (LSU_LD405_Carriage_print x LSU_FinalMirror)
- ✅ feixe até o polígono livre

## Óptica e curso

- ✅ topo da placa z=51.60, plano focal z=51.60 (Δ +0.00)
- ✅ varredura 150 mm cobre a placa (150 mm)
- ✅ curso leva a placa inteira pela linha (sobra 0.0 / 10.0 mm nas pontas)

## Monitor de potência fixo (BPW34 sob o berço)

- ✅ folga até o leque da placa (|X| ≤ 75 no foco): 1.84 mm (mín. 1,0)
- ✅ feixe até o sensor livre de BeamMon_Block_print (interseção 0.000 mm³)
- ✅ feixe até o sensor livre de LSU_Cradle (interseção 0.000 mm³)
- ✅ folga até o topo da mesa (que passa por baixo): 3.00 mm (mín. 2,0)
- ✅ sensor em x = 79.7..82.3 na face (z = 59.5, +7.9 mm do foco); no plano focal equivale a X = 82.3..85.0
- ✅ dentro da sobra da varredura (75 < X < ~108 da LSU)

## Medidor de foco (2 ponteiros 650 nm)

- ✅ feixes livres do bloco e da chapa (interseção 0.000 mm³)
- ❌ pontos convergem a z = 51.32 (plano focal 51.60, Δ -0.28)
- ✅ ponto em y = 167.0: a placa fica sob ele com a mesa em dy = -24 … +85 (curso -75 … +85)
- ✅ folga do bloco até o topo da mesa: 5.49 mm (mín. 2,0)

## Paredes das peças impressas (reprova < 0.8 mm, avisa < 1.2 mm)

- ✅ 17 peças: 1 recalculada(s), 16 sem mudança (cache), 12 s

**Espessura mínima por peça**

| Peça | Parede mínima (mm) | Onde (x, y, z) | Área < 1.2 mm (mm²) | Situação | Origem |
|---|---|---|---|---|---|
| `End_Front_print` | 1.50 | (-50.0, 5.8, 39.5) | 0 | ✅ ok | cache |
| `End_Back_print` | 1.50 | (-49.9, 238.1, 39.5) | 0 | ✅ ok | cache |
| `LM8LUU_Block_L_print` | 1.29 | (-42.6, 132.5, 15.5) | 0 | ✅ ok | cache |
| `LM8LUU_Block_R_print` | 1.29 | (44.6, 132.4, 16.8) | 0 | ✅ ok | cache |
| `Reg_Fence_print` | 1.40 | (-33.9, 39.0, 51.4) | 0 | ✅ ok | cache |
| `Reg_Clamp_print` | 1.50 | (-49.9, 189.4, 51.6) | 0 | ✅ ok | cache |
| `NutBracket_print` | 1.41 | (3.7, 122.0, 18.5) | 0 | ✅ ok | cache |
| `LSU_LD405_Carriage_print` | 1.30 | (102.6, 126.7, 97.9) | 0 | ✅ ok | cache |
| `LSU_LD405_Pedestal_print` | 1.20 | (135.0, 148.4, 91.1) | 0 | ✅ ok | cache |
| `LSU_Standoffs_L_print` | 3.00 | (-155.7, 87.8, 67.5) | 0 | ✅ ok | cache |
| `LSU_Standoffs_R_print` | 3.00 | (142.3, 87.8, 67.5) | 0 | ✅ ok | cache |
| `Post_LF_print` | 2.00 | (-102.7, 100.3, 49.5) | 0 | ✅ ok | cache |
| `Post_LB_print` | 2.00 | (-98.6, 202.2, 49.5) | 0 | ✅ ok | cache |
| `Post_RF_print` | 2.00 | (102.1, 85.6, 49.5) | 0 | ✅ ok | cache |
| `Post_RB_print` | 2.00 | (99.2, 189.5, 49.5) | 0 | ✅ ok | cache |
| `BeamMon_Block_print` | 1.21 | (77.7, 115.7, 55.3) | 0 | ✅ ok | cache |
| `FocusPtr_Block_print` | 2.00 | (7.9, 163.8, 59.3) | 0 | ✅ ok | recalculada |

## Filamento (estimativa da BOM)

- ✅ total ≈ 302 g

| Peça | g |
|---|---|
| `End_Back_print` | 58 |
| `End_Front_print` | 54 |
| `LSU_LD405_Pedestal_print` | 24 |
| `LM8LUU_Block_R_print` | 21 |
| `LM8LUU_Block_L_print` | 21 |
| `Post_RF_print` | 15 |
| `Post_RB_print` | 15 |
| `Post_LF_print` | 15 |
| `Post_LB_print` | 15 |
| `FocusPtr_Block_print` | 15 |
| `NutBracket_print` | 12 |
| `LSU_Standoffs_R_print` | 11 |
| `LSU_Standoffs_L_print` | 11 |
| `LSU_LD405_Carriage_print` | 9 |
| `BeamMon_Block_print` | 7 |
| `Reg_Fence_print` | 1 |
| `Reg_Clamp_print` | 1 |
