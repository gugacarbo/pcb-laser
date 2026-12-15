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
| `cad/vendor/` | STEPs dos fornecedores e `catalogo.toml` (referencial de montagem, pontos, descrição); consulte com `make lib` |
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
| `base_optica.py` | `LSU_BaseOptica_print`: chassi óptico rígido em quadro fechado simétrico apoiado no piso da carcaça (`inner`), com viga frontal fundida ao berço do espelho final, longarinas laterais com rasgo da lente 2, parede traseira com pilares do espelho do fundo, pórtico suspenso da lente 1 sobre o leque 2 e berço de trilhos travados sob a placa do motor |
| `beam_monitor.py`, `focus_pointer.py` | Monitor de potência e medidor de foco |
| `profiles.py`, `pe_perfil.py`, `motors.py`, `fasteners.py` | Perfil 2020, pés deslizantes impressos, NEMA17 e fixadores |
| `biblioteca.py` | Peças de fornecedor do catálogo: `peca(id)`, `ponto(id, nome)`, `buscar()`, `info()` |
| `_util.py`, `_cache.py` | Utilitários e cache de geometria em disco |

## Convenções do modelo

- Use mm e graus. **X** é a varredura; **Y** é o curso da mesa (frente = 0); **Z** aponta para cima.
- `*_print` identifica peças verificadas quanto à espessura de parede, filamento e volume de impressão; `Fix_*` e `Beam_*` ficam fora da checagem de colisões. O grupo `Mesa_Movel` se desloca ao longo do curso; as checagens consideram móvel tudo que estiver nele, inclusive em subpastas.
- `Y_SUBGRUPOS`, em `gen_mvp.py`, distribui as peças do `G_Stage` em subpastas `G_Y_*` pelo prefixo do nome; peça nova sem prefixo correspondente gera aviso na geração.
- Registre contatos intencionais em `CONTACT_OK`, com comentário, e paredes finas intencionais em `WALL_OK`, ambos em `cad/checks.py`. Com bico de 0,4 mm, a checagem reprova abaixo de 0,8 mm e avisa abaixo de 1,2 mm.
- Modele fixadores DIN 912, DIN 7991, DIN 125 e ISO 7380 em `cad/parts/fasteners.py`. Para itens não modelados, use `bom.write_extras` no fim de `gen_mvp.py`.
- Em módulos de peças novos, exponha `parts(d=None)` retornando `[(nome, forma, chave_de_cor), ...]`. Peças estruturais usam `f(P, g, ...)` em coordenadas absolutas e `g = mvp_params.derivadas(P)`; aplique overrides com `P = dict(mvp_params.P, **d)`. Subconjuntos como `focus_pointer` e `beam_monitor` usam coordenadas locais e são posicionados por `gen_mvp.py`.
- Peças compradas prontas entram como STEP catalogado em `cad/vendor/catalogo.toml` e são lidas com `biblioteca.peca(id)`; não leia STEP direto do módulo. Arquivos do SolidWorks precisam ser convertidos antes para STEP. O passo a passo está na skill `biblioteca-pecas` (`.claude/skills/biblioteca-pecas/SKILL.md`).
- Calcule cotas compartilhadas em `derivadas()`. Para funções lentas que retornam formas, siga o padrão de `round_edges`, com `@disk_cached` de `parts/_cache.py`.

## Limitações do modelo atual

- A geometria da LSU foi estimada pelo manual (±15%), sem medidas da peça real. Confira `BR` e `PROFILE` em `lsu_brother.py` antes de usar essas cotas como definitivas. A carcaça é uma caixa impressa compacta (`LSU_Case_print` + `LSU_Lid_print`, parede de 3 mm) dimensionada para os 150 mm úteis: as distâncias ópticas no plano YZ são as da Brother, a largura é assimétrica (`x_left`/`x_right`), e o LD405 fica atrás (+Y) batendo num espelho frontal de 45° (`LSU_FoldMirror`, `fold_x`) que devolve o feixe em −X para a mesma face do polígono (`ld405.parts_folded`) — polígono→lentes→espelhos→janela intactos; a bandeja com as orelhas ocupa 214×162 mm em planta e a tampa plana 188×143 mm.
- O foco da LSU sai de `lsu_brother.optica()`: comprimento óptico fixo do espelho do fundo ao plano focal. `lsu_focus` vale para o espelho final na posição da Brother, e `lsu_fm_shift` desliza o espelho ao longo do feixe que chega. A origem da LSU fica em `(g["sy_lsu"], g["z_exit"])`, não em `sy`; posicione peças da LSU por `sy_lsu` e passe `g["lsu_d"]` a `brother_parts`.
- O medidor de foco em `focus_pointer.py` ainda não foi montado: o furo justo do módulo, a mola e a sensibilidade do ajuste precisam ser conferidos na peça impressa.
- Mantenha `feet=False`: os pés integrados (`feet=True`) provocam `Null shape` na janela do ombro.

Para verificar ou regenerar o modelo, siga [validação e artefatos](TESTS.md).

## Pés das longarinas

Com `feet=False`, quatro pés impressos encaixam no rasgo inferior dos perfis; a montagem é feita deslizando-os pela extremidade. A folga nominal por lado é `profile_foot_clearance` (0,2 mm) e a altura do pé impresso é `pad_h` (8 mm), com borracha adesiva de 2 mm por baixo (10 mm no total). Os quatro cantos da base têm raio de 2 mm e a borracha tem furo Ø8 mm para acesso à trava. Cada pé tem furo passante Ø3,4 mm e rebaixo inferior Ø7,5 × 4,7 mm para M3 e arruela. Cada pé tem parafuso Allen M3×10, arruela M3 e porca M3; a porca entra no alojamento sextavado superior antes da inserção no perfil. O furo não cria rosca no perfil. O parafuso pressiona o fundo do rasgo para travar o pé; confira retenção, ajuste e marcas no perfil real. Para exportar a peça isolada em STEP, use `make peca P=pe_perfil`.
