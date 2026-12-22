# Validação e artefatos do CAD

## Antes de editar

Use GNU Make, Python 3, FreeCAD 1.1 e `uv`; rode `uv sync` uma vez para criar o ambiente build123d das peças (`.venv/`), do qual a montagem depende. `cad/tools/fc.sh` procura `freecadcmd` em `$FREECADCMD`, no `PATH`, na montagem do AppImage aberto, em `~/Applications/squashfs-root/usr/bin/freecadcmd` e, por fim, no AppImage `~/Applications/FreeCAD_1.1*.AppImage` (versão de referência: FreeCAD 1.1.4). Com outra versão, `fc.sh` imprime um aviso `⚠`. Se necessário, aponte `FREECADCMD` para o binário da instalação local. Os scripts acham a raiz do repo por `PCB_ROOT` (exportado por `fc.sh`), por `__file__` ou pela pasta atual; na GUI, defina `__file__` antes do `exec`, como nos exemplos abaixo. Instale o pre-commit do CASA com `make hooks`.

## Checagens locais

Da raiz do repositório:

```bash
make check                           # saída 0 e RESULTADO: OK
make check-tudo                      # inclui espessura de parede; saída 0 e RESULTADO: OK
make peca P=focus_pointer            # inspeciona validade, volume e caixa da peça isolada
make peca P=motors F=nema17          # inspeciona uma função específica
make peca P=cabeceira A="{'end_r_out': 3.0}"  # testa um valor sem editar P
make lib ID=limit_switch_l1          # peça de fornecedor: caixa, furos e pontos no referencial
V=1 make check                       # mostra a saída completa
```

Ao alterar `cad/b123d/`, confira primeiro a peça correspondente com `make peca P=<módulo>` e depois rode `make check` na montagem. Use `make check-tudo` quando precisar medir paredes; a primeira execução pode ser mais lenta até preencher o cache.

`make check` e `make check-tudo` trabalham em `build/` (`PCB_OUT`) e gravam o relatório completo em `build/checagem.md`. Não alteram o modelo oficial, a BOM nem `docs/checagem.md`. Use os resultados numéricos para validar geometria; só solicite imagem da GUI quando o usuário quiser vê-la.

`make check` também roda `cad/b123d/testar_espelho.py`, `cad/b123d/testar_apoios.py`, `cad/b123d/testar_rotor_laser.py`, `cad/tests/pe_perfil.py` e `cad/tests/biblioteca.py` (catálogo de `cad/vendor/`).

Se a ponte com o build123d falhar, o erro completo fica em `.cache/ponte/servidor.log`. `FC_NO_CACHE=1` ignora o cache das peças; `make limpar` **apaga** `build/` e `.cache/`, ambos ignorados pelo Git.

## Comparar com a versão antiga em FreeCAD

```bash
cad/tools/fc.sh cad/b123d/referencia_fc.py       # grava as formas de cad/parts/ em build/ref123d/
uv run python cad/b123d/conferir.py mesa berco   # compara; sem argumentos, todos os módulos
ANTIGA=1 make peca P=mesa                        # inspeciona a peça antiga
```

Serve para provar que uma refatoração não mudou a geometria. Uma mudança de projeto feita só em `cad/b123d/` passa a acusar diferença, o que é esperado. Falha conhecida: `linear_motion.nut_bracket`, com as medidas padrão da função (0,75 mm³); `nut_bracket_montagem`, com as medidas da máquina, passa. `lsu_brother.brother_parts` acusa o `LSU_BackMirror` 1 mm mais para trás, de propósito: a face refletora é que passa pelo ponto óptico. `base_optica` não está nos casos porque a versão build123d já evoluiu.

## Inspecionar um grupo na GUI

```bash
make grupo G=base                # gera build/grupos/base.FCStd
make grupo G=mesa CTX=1          # inclui o restante da máquina transparente
make grupo G=mesa CTX=base,fixacoes  # contexto só dos grupos listados
make grupo G=mesa/carro          # um subgrupo do Y
```

Os grupos são `base` (`G_Frame`), `mesa` (`G_Stage`), `lsu` (`G_LSU`) e `fixacoes` (`G_Fix`). A `mesa` tem subgrupos (`mesa/mesa`, `mesa/carro`, `mesa/porca`, `mesa/guias`, `mesa/acionamento`, `mesa/fimcurso`); o arquivo extraído mantém as subpastas e usa `_` no lugar de `/` (`abrir("mesa/carro")` resolve isso). Para abrir o resultado no console Python da GUI:

```python
__file__ = "<repo>/cad/tools/cores.py"; exec(open(__file__).read())
abrir("base")
```

Para inspecionar a montagem completa, rode `make check` e use `abrir("mvp")`. A função `abrir()` fecha e reabre a cópia de `build/`, aplicando as propriedades `Cor`, `Transparencia` e `Oculto`. Para aplicar essas propriedades apenas ao documento já ativo na GUI, use `colorir()`.

## Regenerar arquivos oficiais

Só regenere quando a entrega pedir atualização dos artefatos oficiais. Não edite à mão `docs/bom_v2.md`, `docs/checagem.md` ou os CSVs de `cad/gerados/`.

1. Na GUI do FreeCAD (console Python ou MCP `execute_code`), execute `__file__ = "<repo>/cad/gen_mvp.py"; exec(open(__file__).read())`, trocando `<repo>` pela pasta do checkout.
2. Da raiz, rode `cad/checar.sh` para atualizar o relatório oficial.

A GUI preserva as cores no `cad/mvp.FCStd`. A alternativa `make oficial` regrava os arquivos oficiais **sem cores**: só use com a GUI fechada e avise o usuário.
