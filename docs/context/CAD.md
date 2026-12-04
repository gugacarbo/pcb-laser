# CAD — estrutura e convenções

O modelo atual é a **v2 MVP**: dois perfis 2020, cabeceiras impressas, mesa em varões Ø8 com fuso Tr8 e NEMA17, e LSU Brother LU7176001 (MFC-8890DW) num berço de alumínio. As decisões e contas estão no [documento de design](../design.md), §6.4 (MVP) e §6.5 (LSU). Use Python no FreeCAD 1.1, com `Part`, sem PartDesign ou Sketcher.

## Mapa do CAD

| Caminho (a partir da raiz) | O que é |
| --- | --- |
| `cad/mvp_params.py` | Valores de projeto em `P` e cotas compartilhadas em `derivadas(P)`; ajuste os valores aqui |
| `cad/gen_mvp.py` | Montagem em `build()`: posicionamento, grupos, cores e itens extras da BOM |
| `cad/mvp.FCStd` | Modelo oficial, com as cores da GUI |
| `cad/checks.py`, `cad/checar.sh` | Checagens de colisões, folgas, óptica, paredes e filamento; exceções em `CONTACT_OK`, `WALL_OK` e `DESIGN_GAPS` |
| `cad/bom.py`, `cad/gerados/` | Gerador e CSVs versionados da lista de materiais; veja também [BOM v2](../bom_v2.md) |
| `cad/analise/` | `wall_thickness.py` (checagem), `marcar_paredes.py` (GUI) e `fem_cabeceiras.py` (CalculiX) |
| `cad/tools/` | `fc.sh` localiza o `freecadcmd`; `gerar.py`, `peca.py` e `grupo.py` são usados pelo Makefile; `cores.py` é usado na GUI |
| `cad/vendor/` | STEPs dos fornecedores |
| `docs/fotos_v2/`, `docs/referencias/` | Imagens do modelo, manual e figuras da Brother |

GUI e MCP usam caminhos absolutos para `cad/gen_mvp.py`, `cad/checks.py`, `cad/bom.py` e `cad/analise/*.py`. Ao mover um desses pontos de entrada, atualize os `exec(open(...))` e as referências nos docs. No console do FreeCAD, `gen_mvp.py` já recarrega `parts.*` e `mvp_params`.

Para localizar um trecho da montagem, use `grep -n '# =====' cad/gen_mvp.py`: base/cabeceiras, mesa Y, LSU e berço, fixações, mesa móvel, extras da BOM e parâmetros.

| Módulo em `cad/parts/` | Peças e utilidades |
| --- | --- |
| `cabeceira.py` | `End_Front_print`, `End_Back_print` e `Endstop_Switch` |
| `mesa.py` | `Table`, `PCB_Board`, parafusos, `Reg_Fence_print`, `Reg_Clamp_print` e `furos()` |
| `berco.py` | Pilares `Post_*_print` e chapa `LSU_Cradle` |
| `linear_motion.py` | Varões, LM8LUU e seus blocos, fuso Tr8, porca, suporte e acoplador |
| `lsu_brother.py`, `ld405.py` | LSU Brother, suas colunas e o diodo de 405 nm |
| `beam_monitor.py`, `focus_pointer.py` | Monitor de potência e medidor de foco |
| `profiles.py`, `motors.py`, `fasteners.py` | Perfil 2020, NEMA17 e fixadores |
| `_util.py`, `_cache.py` | Utilitários e cache de geometria em disco |

## Convenções do modelo

- Use mm e graus. **X** é a varredura; **Y** é o curso da mesa (frente = 0); **Z** aponta para cima.
- `*_print` identifica peças verificadas quanto à espessura de parede, filamento e volume de impressão; `Fix_*` e `Beam_*` ficam fora da checagem de colisões. O grupo `Mesa_Movel` se desloca ao longo do curso; as checagens consideram móvel tudo que estiver nele, inclusive em subpastas.
- `Y_SUBGRUPOS`, em `gen_mvp.py`, distribui as peças do `G_Stage` em subpastas `G_Y_*` pelo prefixo do nome; peça nova sem prefixo correspondente gera aviso na geração.
- Registre contatos intencionais em `CONTACT_OK`, com comentário, e paredes finas intencionais em `WALL_OK`, ambos em `cad/checks.py`. Com bico de 0,4 mm, a checagem reprova abaixo de 0,8 mm e avisa abaixo de 1,2 mm.
- Modele fixadores DIN 912, DIN 7991, DIN 125 e ISO 7380 em `cad/parts/fasteners.py`. Para itens não modelados, use `bom.write_extras` no fim de `gen_mvp.py`.
- Em módulos de peças novos, exponha `parts(d=None)` retornando `[(nome, forma, chave_de_cor), ...]`. Peças estruturais usam `f(P, g, ...)` em coordenadas absolutas e `g = mvp_params.derivadas(P)`; aplique overrides com `P = dict(mvp_params.P, **d)`. Subconjuntos como `focus_pointer` e `beam_monitor` usam coordenadas locais e são posicionados por `gen_mvp.py`.
- Calcule cotas compartilhadas em `derivadas()`. Para funções lentas que retornam formas, siga o padrão de `round_edges`, com `@disk_cached` de `parts/_cache.py`.

## Limitações do modelo atual

- A geometria da LSU foi estimada pelo manual (±15%), sem medidas da peça real. Confira `BR` e `PROFILE` em `lsu_brother.py` antes de usar essas cotas como definitivas.
- O medidor de foco em `focus_pointer.py` é um esboço.
- Mantenha `feet=False`: os pés integrados (`feet=True`) provocam `Null shape` na janela do ombro.

Para verificar ou regenerar o modelo, siga [validação e artefatos](TESTS.md).
