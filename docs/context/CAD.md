# CAD — estrutura e convenções

O modelo atual é a **v2 MVP**: dois perfis 2020, cabeceiras impressas, mesa em varões Ø8 com fuso Tr8 e NEMA17, e LSU Brother LU7176001 (MFC-8890DW) num berço de alumínio. As decisões e contas estão no [documento de design](../design.md), §6.4 (MVP) e §6.5 (LSU). As **peças** são Python com build123d (`cad/b123d/`); a **montagem**, as checagens e a BOM rodam no FreeCAD 1.1, com `Part`, sem PartDesign ou Sketcher.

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
| `cad/b123d/`, `pyproject.toml`, `uv.lock` | Peças em build123d, no ambiente do `uv` (`uv sync`). `uv run python cad/b123d/ver.py` mostra a base óptica e o suporte do espelho em http://localhost:32323, com recarga automática. O servidor MCP `build123d-mcp` é registrado em `.mcp.json` |
| `cad/ponte.py`, `cad/b123d/servidor.py` | Ponte: `modulo("fasteners")` dá ao FreeCAD as funções e constantes do módulo build123d; as formas vêm em BREP, com cache em `.cache/ponte/` |
| `cad/parts/` | Versão antiga das peças, em FreeCAD: só referência para `conferir.py`. A montagem usa dela apenas `_util.py`; `make lib` usa `biblioteca.py` |
| `docs/fotos_v2/`, `docs/referencias/` | Imagens do modelo, manual e figuras da Brother |

GUI e MCP usam caminhos absolutos para `cad/gen_mvp.py`, `cad/checks.py`, `cad/bom.py` e `cad/analise/*.py`. Ao mover um desses pontos de entrada, atualize os `exec(open(...))` e as referências nos docs. No console do FreeCAD, `gen_mvp.py` já recarrega `parts.*` e `mvp_params`.

Para localizar um trecho da montagem, use `grep -n '# =====' cad/gen_mvp.py`: base/cabeceiras, mesa Y, LSU e berço, fixações, mesa móvel, extras da BOM e parâmetros.

| Módulo em `cad/b123d/` | Peças e utilidades |
| --- | --- |
| `cabeceira.py` | `End_Front_print`, `End_Back_print` e `Endstop_Switch` |
| `mesa.py` | `Table`, `PCB_Board`, parafusos, `Reg_Fence_print`, `Reg_Clamp_print` e `furos()` |
| `berco.py` | Pilares `Post_*_print` e chapa `LSU_Cradle` |
| `linear_motion.py` | Varões, LM8LUU e seus blocos, fuso Tr8, porca, suporte e acoplador |
| `lsu_brother.py`, `ld405.py` | LSU Brother, suas colunas e o diodo de 405 nm |
| `base_optica.py` | `LSU_BaseOptica_print`: barra da frente (espelho final), blocos da lente 2, uma parede inclinada por lado rente ao leque, torres com os blocos da lente 1 e parede traseira com nervuras e viga. O lado +X é modelado, suavizado (raios e chanfros) e espelhado; os cortes ópticos vêm depois, com quinas exatas |
| `espelho_fundo.py` | Suporte ajustável do espelho do fundo (`LSU_MirrorMount_*`): três esferas, dois M3 com mola e um parafuso de ajuste atrás da base; também faz a janela, o cone e o V na base. `testar_espelho.py` confere contato, curso e retirada |
| `apoios_opticos.py` | Assentos das lentes na base (ressaltos, filetes, canais), garras com mola `LSU_LensClamp_*`, calço `LSU_LensShim_0p3` e ressaltos do espelho final. `testar_apoios.py` confere contatos, retirada, colisões e feixes |
| `rotor_laser.py` | Placa removível do motor do polígono (`LSU_RotorMount_*`) e carro ajustável do laser (`LSU_LaserMount_*`), com os assentos na base. `testar_rotor_laser.py` confere contatos, colisões, feixes, curso da mira e acesso das chaves |
| `beam_monitor.py`, `focus_pointer.py` | Monitor de potência e medidor de foco |
| `profiles.py`, `pe_perfil.py`, `motors.py`, `fasteners.py` | Perfil 2020, pés deslizantes impressos, NEMA17 e fixadores |
| `biblioteca.py` | Peças de fornecedor do catálogo: `peca(id)`, `ponto(id, nome)`, `buscar()`, `info()` |
| `_comum.py` | Utilitários: `box`, `cyl`, `extrude`, `moved`, `placed`, `round_edges`, `params()` |
| `casos.py`, `referencia_fc.py`, `conferir.py` | Comparação com a versão antiga ([validação](TESTS.md)) |

## Convenções do modelo

- Use mm e graus. **X** é a varredura; **Y** é o curso da mesa (frente = 0); **Z** aponta para cima.
- `*_print` identifica peças verificadas quanto à espessura de parede, filamento e volume de impressão; `Fix_*` e `Beam_*` ficam fora da checagem de colisões. O grupo `Mesa_Movel` se desloca ao longo do curso; as checagens consideram móvel tudo que estiver nele, inclusive em subpastas.
- `Y_SUBGRUPOS`, em `gen_mvp.py`, distribui as peças do `G_Stage` em subpastas `G_Y_*` pelo prefixo do nome; peça nova sem prefixo correspondente gera aviso na geração.
- Registre contatos intencionais em `CONTACT_OK`, com comentário, e paredes finas intencionais em `WALL_OK`, ambos em `cad/checks.py`. Com bico de 0,4 mm, a checagem reprova abaixo de 0,8 mm e avisa abaixo de 1,2 mm.
- Modele fixadores DIN 912, DIN 7991, DIN 125 e ISO 7380 em `cad/b123d/fasteners.py`. Para itens não modelados, use `bom.write_extras` no fim de `gen_mvp.py`.
- Em módulos de peças novos, exponha `parts(d=None)` retornando `[(nome, forma, chave_de_cor), ...]`. Peças estruturais usam `f(P, g, ...)` em coordenadas absolutas e `g = mvp_params.derivadas(P)`; aplique overrides com `P = dict(mvp_params.P, **d)`. Subconjuntos como `focus_pointer` e `beam_monitor` usam coordenadas locais e são posicionados por `gen_mvp.py`.
- Peças compradas prontas entram como STEP catalogado em `cad/vendor/catalogo.toml` e são lidas com `biblioteca.peca(id)`; não leia STEP direto do módulo. Arquivos do SolidWorks precisam ser convertidos antes para STEP. O passo a passo está na skill `biblioteca-pecas` (`.claude/skills/biblioteca-pecas/SKILL.md`).
- Calcule cotas compartilhadas em `derivadas()`. Os módulos de `cad/b123d/` não importam FreeCAD nem `cad/parts/`; argumentos e retornos usados pela montagem devem ser números, textos, `Vector`, formas ou listas, tuplas e dicts deles, que é o que a ponte transporta.
- As booleanas do build123d limpam o resultado (fundem faces) por padrão; use `SkipClean` quando a contagem de faces importar, como nas cores por face de `cabeceira.micro_chave`.

## Limitações do modelo atual

- A geometria da LSU foi estimada pelo manual (±15%), sem medidas da peça real. Confira `BR` e `PROFILE` em `lsu_brother.py` antes de usar essas cotas como definitivas. A carcaça é uma caixa impressa compacta (`LSU_Case_print` + `LSU_Lid_print`, parede de 3 mm) dimensionada para os 150 mm úteis: as distâncias ópticas no plano YZ são as da Brother, a largura é assimétrica (`x_left`/`x_right`), e o LD405 fica do lado +X, apontado em −X direto para a face do polígono (`ld405.parts_direct`), sem espelho de 45°. A furação do motor (`motor_furos` em `rotor_laser.py`) também é estimada; a bandeja com as orelhas ocupa 214×162 mm em planta e a tampa plana 188×143 mm.
- O foco da LSU sai de `lsu_brother.optica()`: comprimento óptico fixo do espelho do fundo ao plano focal. `lsu_focus` vale para o espelho final na posição da Brother, e `lsu_fm_shift` desliza o espelho ao longo do feixe que chega. A origem da LSU fica em `(g["sy_lsu"], g["z_exit"])`, não em `sy`; posicione peças da LSU por `sy_lsu` e passe `g["lsu_d"]` a `brother_parts`.
- O medidor de foco em `focus_pointer.py` ainda não foi montado: o furo justo do módulo, a mola e a sensibilidade do ajuste precisam ser conferidos na peça impressa.
- Mantenha `focus_ptr=False`: na altura atual da montagem (`ht` acima de ~15,1 mm) o contorno do balancim em `focus_pointer._rocker_raw` se cruza e a peça sai inválida.
- Mantenha `feet=False`: os pés integrados (`feet=True`) provocavam `Null shape` na janela do ombro na versão FreeCAD; a versão build123d gera sólidos, mas não foi conferida.

Para verificar ou regenerar o modelo, siga [validação e artefatos](TESTS.md).

## Pés das longarinas

Com `feet=False`, quatro pés impressos encaixam no rasgo inferior dos perfis; a montagem é feita deslizando-os pela extremidade. A folga nominal por lado é `profile_foot_clearance` (0,2 mm) e a altura do pé impresso é `pad_h` (8 mm), com borracha adesiva de 2 mm por baixo (10 mm no total). Os quatro cantos da base têm raio de 2 mm e a borracha tem furo Ø8 mm para acesso à trava. Cada pé tem furo passante Ø3,4 mm e rebaixo inferior Ø7,5 × 4,7 mm para M3 e arruela. Cada pé tem parafuso Allen M3×10, arruela M3 e porca M3; a porca entra no alojamento sextavado superior antes da inserção no perfil. O furo não cria rosca no perfil. O parafuso pressiona o fundo do rasgo para travar o pé; confira retenção, ajuste e marcas no perfil real. Para exportar a peça isolada em STEP, use `make peca P=pe_perfil`.
