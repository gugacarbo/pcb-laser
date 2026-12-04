# PCB Laser: guia para agentes

Exposição de PCB com laser 405 nm, usando a LSU (polígono) de uma impressora laser Brother
LU7176001 (MFC-8890DW). A máquina atual é a **v2 MVP**: 2 perfis 2020, cabeceiras impressas,
mesa em varões Ø8 + fuso Tr8 + NEMA17, LSU num berço de alumínio. O CAD é **código Python
para o FreeCAD 1.1** (módulo `Part`, sem PartDesign ou Sketcher). Escreva os textos em português.

## Mapa

| Caminho | O que é |
|---|---|
| `cad/gen_mvp.py` | gera a máquina inteira (`build()`, ~800 linhas); parâmetros no dict `P` no topo |
| `cad/mvp.FCStd` | modelo oficial (gerado na GUI, com cores) |
| `cad/checks.py`, `cad/checar.sh` | checagens: colisões, folgas, óptica, paredes, filamento; exceções em `CONTACT_OK`, `WALL_OK`, `DESIGN_GAPS` |
| `cad/bom.py` | BOM gerada do modelo → `cad/gerados/bom_v2*.csv`, `docs/bom_v2.md` |
| `cad/parts/` | peças, uma por módulo; `_util.py` utilidades, `_cache.py` cache em disco |
| `cad/analise/` | `wall_thickness.py` (usado pelo checks), `marcar_paredes.py` (GUI), `fem_cabeceiras.py` (CalculiX) |
| `cad/tools/` | `fc.sh` (acha/roda o freecadcmd), `gerar.py`, `peca.py` (usados pelo Makefile) |
| `cad/vendor/` | STEPs de fornecedor |
| `cad/gerados/` | saídas versionadas (BOM em CSV): não edite à mão |
| `cad/historico/` | v0 (MGN12) e v1, congeladas: não leia nem altere sem pedido |
| `docs/design.md` | decisões e contas (v2 = §6.4; LSU = §6.5) |
| `docs/bom_v2.md`, `docs/checagem.md` | gerados: não edite à mão |
| `docs/fotos_v2/`, `docs/referencias/` | imagens do modelo; manual e figuras da Brother |
| `build/`, `cad/.cache/` | saídas locais do make e cache (ignorados pelo git) |

Pontos de entrada com caminho absoluto (usados pela GUI/MCP): `cad/gen_mvp.py`, `cad/checks.py`,
`cad/bom.py`, `cad/analise/*.py`. Não os mova sem atualizar os `exec(open(...))` e os docs.

Seções do `gen_mvp.py` (use `grep -n "# =====" cad/gen_mvp.py` e leia só a que precisa):
Base/cabeceiras, Mesa Y, LSU + berço, Fixações, Mesa móvel, BOM extras, Parâmetros.

## Ciclo de trabalho (use o Makefile)

```bash
make check                      # gera em build/ (só se algum .py mudou) e checa; mostra só ✗/⚠
make peca P=focus_pointer       # uma peça isolada: validade, volume, caixa (~1 s)
make peca P=motors F=nema17     # função específica; A='args' para argumentos
make check-tudo                 # inclui espessura de parede (lenta na 1ª vez; tem cache)
V=1 make check                  # saída completa
```

- Ao mexer numa peça de `cad/parts/`, rode primeiro `make peca` e depois `make check`.
- O ciclo grava em `build/` (`PCB_OUT`) e **não toca** em `cad/mvp.FCStd`, na BOM nem em
  `docs/checagem.md`. O relatório completo fica em `build/checagem.md`. Leia só se precisar.
- **Arquivos oficiais**: gere na GUI do FreeCAD, que é a única forma de manter as cores. Pelo
  MCP do FreeCAD, use `execute_code` com
  `exec(open("/home/gustavo/apps/pcb-laser/cad/gen_mvp.py").read())`, depois `cad/checar.sh`.
  `make oficial` faz o mesmo sem interface, mas o arquivo fica **sem cores**: só use quando a
  GUI estiver fechada, e avise o usuário.
- Não peça screenshots (`get_view`) para conferir geometria. Os números de `make check` e
  `make peca` bastam. Imagem só quando o usuário quiser ver.
- Antes de qualquer commit: `make check` deve terminar com `RESULTADO: OK`.

## Convenções do modelo

- mm, graus. Eixos: **X** = varredura do laser, **Y** = curso da mesa (frente = 0), **Z** = para cima.
- Nome de objeto define o comportamento:
  - `*_print`: peça impressa. Entra na checagem de parede, no filamento e no limite da mesa
    da impressora.
  - `Fix_*` e `Beam_*`: fora das colisões.
  - Grupo `Mesa_Movel`: a parte que se move no curso.
- Tocar/cruzar de propósito → acrescente o par em `CONTACT_OK` (checks.py), com comentário.
- Parede fina de propósito → `WALL_OK`. Limites: reprova < 0,8 mm e avisa < 1,2 mm (bico 0,4).
- Fixações seguem DIN/ISO (DIN 912, 7991, 125; ISO 7380), modeladas em `parts/fasteners.py`. O que não
  é modelado entra na BOM pela lista em `bom.write_extras` (fim do `gen_mvp.py`).
- Peça nova em `cad/parts/<nome>.py`: exponha `parts(d=None)` devolvendo `[(nome, forma, chave_de_cor), ...]`
  em coordenadas locais (veja `focus_pointer.py`/`beam_monitor.py`); o `gen_mvp.py` posiciona.
- Ao editar no console do FreeCAD, os módulos `parts.*` ficam em cache: o `gen_mvp.py` já os recarrega.

## Desempenho

- Geração ~15 s com cache, ~22 s sem. Checagem rápida ~18 s.
- `round_edges` é cacheado em `cad/.cache/` (chave = forma + parâmetros + código). Para
  outra função lenta que devolve formas, use `@disk_cached` de `parts/_cache.py`.
- `FC_NO_CACHE=1` ignora o cache. `make limpar` apaga `build/` e o cache.

## Estado e pendências

- A LSU foi modelada pelo manual (±15%). As medidas reais ainda faltam (`parts/lsu_brother.py`, `BR`/`PROFILE`).
- O medidor de foco (`parts/focus_pointer.py`) é esboço.
