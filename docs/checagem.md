# Relatório das checagens do modelo

Gerado por `cad/checks.py` em 2026-12-03 23:52, a partir de `cad/mvp.FCStd`. Não edite: ele é refeito a cada `cad/checar.sh`.

Resultado: **OK**: 0 aviso(s)

## Peças

- ✅ todas as formas válidas
- ✅ 16 peças impressas, 21 sólidos, cabem em 220×220×250

## Colisões

- ✅ 35 peças fixas sem interferência
- ✅ mesa móvel sem interferência em 9 posições (-75 → +85)

## Folgas

- ✅ LM8LUU_Block_L_print x End_Front_print: 2.00 mm (dy=-75)
- ✅ LM8LUU_Block_R_print x End_Front_print: 2.00 mm (dy=-75)
- ✅ LM8LUU_Block_L_print x End_Back_print: 2.00 mm (dy=+85)
- ✅ LM8LUU_Block_R_print x End_Back_print: 2.00 mm (dy=+85)
- ✅ NutBracket_print x Coupler_5x8: 2.00 mm (dy=+85)
- ✅ PCB_Board x BeamMon_Block_print: 2.05 mm (dy=-75)
- ✅ Reg_Clamp_Scr_M3x6_DIN912 x End_Back_print: 2.10 mm (dy=+45)
- ✅ NutBracket_print x LeadScrew_Tr8_core: 2.45 mm (dy=+5)
- ✅ LSU acima da chapa do berço: 2.00 mm
- ✅ coluna esquerda x carcaça: 2.00 mm
- ✅ coluna direita x carcaça: 2.00 mm
- ✅ pilares x carcaça: 5.00 mm
- ✅ 6 calços encostados nas orelhas

## Diodo 405 nm (dentro da LSU)

- ✅ 29 objetos (53 sólidos) sem interferência entre si nem com carcaça, tampa, óptica e berço
- ✅ folga até a tampa: 1.00 mm (LSU_LD405_Slit)
- ✅ porcas sob o piso x chapa do berço: 2.53 mm
- ✅ folga até leques/espelho final: 3.52 mm (LSU_LD405_Carriage_print x LSU_FinalMirror)
- ✅ feixe até o polígono livre

## Óptica e curso

- ✅ topo da placa z=50.60, plano focal z=50.60 (Δ +0.00)
- ✅ varredura 150 mm cobre a placa (150 mm)
- ✅ curso leva a placa inteira pela linha (sobra 0.0 / 10.0 mm nas pontas)

## Monitor de potência fixo (BPW34 sob o berço)

- ✅ folga até o leque da placa (|X| ≤ 75 no foco): 1.84 mm (mín. 1,0)
- ✅ feixe até o sensor livre de BeamMon_Block_print (interseção 0.000 mm³)
- ✅ feixe até o sensor livre de LSU_Cradle (interseção 0.000 mm³)
- ✅ folga até o topo da mesa (que passa por baixo): 3.00 mm (mín. 2,0)
- ✅ sensor em x = 79.7..82.3 na face (z = 58.5, +7.9 mm do foco); no plano focal equivale a X = 82.3..85.0
- ✅ dentro da sobra da varredura (75 < X < ~108 da LSU)

## Paredes das peças impressas (reprova < 0.8 mm, avisa < 1.2 mm)

- ✅ 16 peças: 11 recalculada(s), 5 sem mudança (cache), 85 s

**Espessura mínima por peça**

| Peça | Parede mínima (mm) | Onde (x, y, z) | Área < 1.2 mm (mm²) | Situação | Origem |
|---|---|---|---|---|---|
| `End_Front_print` | 1.50 | (-50.0, 5.8, 39.5) | 0 | ✅ ok | cache |
| `End_Back_print` | 1.50 | (-49.9, 238.1, 39.5) | 0 | ✅ ok | cache |
| `LM8LUU_Block_L_print` | 1.29 | (-42.6, 132.5, 15.5) | 0 | ✅ ok | cache |
| `LM8LUU_Block_R_print` | 1.29 | (44.6, 132.4, 16.8) | 0 | ✅ ok | cache |
| `Reg_Fence_print` | 1.40 | (-33.9, 39.0, 50.4) | 0 | ✅ ok | recalculada |
| `Reg_Clamp_print` | 1.50 | (-49.9, 189.4, 50.6) | 0 | ✅ ok | recalculada |
| `NutBracket_print` | 1.41 | (3.7, 122.0, 18.5) | 0 | ✅ ok | cache |
| `LSU_LD405_Carriage_print` | 1.30 | (102.6, 126.7, 96.9) | 0 | ✅ ok | recalculada |
| `LSU_LD405_Pedestal_print` | 1.20 | (135.0, 148.4, 90.1) | 0 | ✅ ok | recalculada |
| `LSU_Standoffs_L_print` | 3.00 | (-155.7, 87.8, 66.5) | 0 | ✅ ok | recalculada |
| `LSU_Standoffs_R_print` | 3.00 | (141.9, 90.8, 66.5) | 0 | ✅ ok | recalculada |
| `Post_LF_print` | 2.00 | (-103.0, 99.4, 48.5) | 0 | ✅ ok | recalculada |
| `Post_LB_print` | 2.00 | (-101.9, 201.3, 48.5) | 0 | ✅ ok | recalculada |
| `Post_RF_print` | 2.00 | (97.3, 88.3, 48.5) | 0 | ✅ ok | recalculada |
| `Post_RB_print` | 2.00 | (100.4, 201.9, 48.5) | 0 | ✅ ok | recalculada |
| `BeamMon_Block_print` | 1.21 | (77.7, 115.7, 54.3) | 0 | ✅ ok | recalculada |

## Filamento (estimativa da BOM)

- ✅ total ≈ 287 g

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
| `NutBracket_print` | 12 |
| `LSU_Standoffs_R_print` | 11 |
| `LSU_Standoffs_L_print` | 11 |
| `LSU_LD405_Carriage_print` | 9 |
| `BeamMon_Block_print` | 7 |
| `Reg_Fence_print` | 1 |
| `Reg_Clamp_print` | 1 |
