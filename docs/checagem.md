# Relatório das checagens do modelo

Gerado por `cad/checks.py` em 2026-12-15 18:41, a partir de `cad/mvp.FCStd`. Não edite: ele é refeito a cada `cad/checar.sh`.

Resultado: **OK**: 7 aviso(s)

## Problemas

- ⚠️ **Folgas**: LSU acima da chapa do berço: objeto ausente (LSU_Case_print / LSU_Cradle)
- ⚠️ **Folgas**: coluna esquerda x carcaça: objeto ausente (LSU_Case_print / LSU_Standoffs_L_print)
- ⚠️ **Folgas**: coluna direita x carcaça: objeto ausente (LSU_Case_print / LSU_Standoffs_R_print)
- ⚠️ **Folgas**: pilares x carcaça: objeto ausente (LSU_Case_print / Post_)
- ⚠️ **Folgas**: medidor de foco x fundo da caixa: objeto ausente (LSU_Case_print / FocusPtr_Block_print)
- ⚠️ **Folgas**: módulos 650 nm x fundo da caixa: objeto ausente (LSU_Case_print / FocusPtr_Laser650)
- ⚠️ **Folgas**: balancim do medidor x fundo da caixa: objeto ausente (LSU_Case_print / FocusPtr_Rocker_print)

## Peças

- ✅ todas as formas válidas
- ✅ 21 peças impressas, 26 sólidos, cabem em 220×220×250

## Colisões

- ✅ 64 peças fixas sem interferência
- ✅ mesa móvel sem interferência em 9 posições (-75 → +85)

## Folgas

- ✅ LM8LUU_Block_L_print x End_Front_print: 2.00 mm (dy=-75)
- ✅ LM8LUU_Block_R_print x End_Front_print: 2.00 mm (dy=-75)
- ✅ LM8LUU_Block_L_print x End_Back_print: 2.00 mm (dy=+85)
- ✅ LM8LUU_Block_R_print x End_Back_print: 2.00 mm (dy=+85)
- ✅ NutBracket_print x Coupler_5x8: 2.00 mm (dy=+85)
- ✅ PCB_Board x BeamMon_Block_print: 2.05 mm (dy=-75)
- ✅ NutBracket_print x LeadScrew_Tr8_core: 2.45 mm (dy=+5)
- ⚠️ LSU acima da chapa do berço: objeto ausente (LSU_Case_print / LSU_Cradle)
- ⚠️ coluna esquerda x carcaça: objeto ausente (LSU_Case_print / LSU_Standoffs_L_print)
- ⚠️ coluna direita x carcaça: objeto ausente (LSU_Case_print / LSU_Standoffs_R_print)
- ⚠️ pilares x carcaça: objeto ausente (LSU_Case_print / Post_)
- ⚠️ medidor de foco x fundo da caixa: objeto ausente (LSU_Case_print / FocusPtr_Block_print)
- ⚠️ módulos 650 nm x fundo da caixa: objeto ausente (LSU_Case_print / FocusPtr_Laser650)
- ⚠️ balancim do medidor x fundo da caixa: objeto ausente (LSU_Case_print / FocusPtr_Rocker_print)

## Diodo 405 nm (dentro da LSU)

- ✅ 8 objetos (10 sólidos) sem interferência entre si nem com carcaça, tampa, óptica e berço
- ✅ folga até leques/espelho final: 8.06 mm (LSU_LD405_Heatsink x Beam_Fan_2)
- ✅ feixe até o polígono livre

## Óptica e curso

- ✅ topo da placa z=51.60, plano focal z=51.60 (Δ +0.00)
- ✅ varredura 150 mm cobre a placa (150 mm)
- ✅ curso leva a placa inteira pela linha (sobra 0.0 / 10.0 mm nas pontas)

## Monitor de potência fixo (BPW34 sob o berço)

- ✅ folga até o leque da placa (|X| ≤ 75 no foco): 1.94 mm (mín. 1,0)
- ✅ feixe até o sensor livre de BeamMon_Block_print (interseção 0.000 mm³)
- ✅ feixe até o sensor livre de LSU_Cradle (interseção 0.000 mm³)
- ✅ folga até o topo da mesa (que passa por baixo): 3.00 mm (mín. 2,0)
- ✅ sensor em x = 79.7..82.3 na face (z = 59.5, +7.9 mm do foco); no plano focal equivale a X = 83.6..86.4
- ✅ dentro da sobra da varredura (75 < X < ~108 da LSU)

## Medidor de foco (2 ponteiros 650 nm)

- ✅ feixes livres do bloco e da chapa (interseção 0.000 mm³)
- ✅ pontos convergem a z = 51.60 (plano focal 51.60, Δ +0.00)
- ✅ ponto em y = 167.0: a placa fica sob ele com a mesa em dy = -24 … +85 (curso -75 … +85)
- ✅ folga do bloco até o topo da mesa: 6.55 mm (mín. 2,0)
- ✅ balancim gira ±5° sem tocar no bloco (interseção 0.000 mm³)
- ✅ ajuste: alavanca 9.7 mm; 1 volta do M3 = 2.95° = +1.17 mm na altura do cruzamento (apertar sobe); faixa ±5° = -2.0 … +2.0 mm
- ✅ chave Ø3 x 150 pela direita até o parafuso de ajuste (z = 62.2): livre
- ✅ visada pela frente (olho em y = 0, z = 74.5) até o ponto: livre

## Filamento (estimativa da BOM)

- ✅ total ≈ 391 g

| Peça | g |
|---|---|
| `LSU_BaseOptica_print` | 89 |
| `End_Back_print` | 58 |
| `End_Front_print` | 54 |
| `FocusPtr_Block_print` | 26 |
| `LM8LUU_Block_R_print` | 21 |
| `LM8LUU_Block_L_print` | 21 |
| `Post_RF_print` | 15 |
| `Post_RB_print` | 15 |
| `Post_LF_print` | 15 |
| `Post_LB_print` | 15 |
| `NutBracket_print` | 12 |
| `LSU_Standoffs_R_print` | 11 |
| `LSU_Standoffs_L_print` | 11 |
| `BeamMon_Block_print` | 9 |
| `Foot_Profile_R_Front_print` | 4 |
| `Foot_Profile_R_Back_print` | 4 |
| `Foot_Profile_L_Front_print` | 4 |
| `Foot_Profile_L_Back_print` | 4 |
| `FocusPtr_Rocker_print` | 2 |
| `Reg_Fence_print` | 1 |
| `Reg_Clamp_print` | 1 |
