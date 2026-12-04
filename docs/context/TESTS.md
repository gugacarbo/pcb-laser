# Validação e artefatos do CAD

## Antes de editar

Use GNU Make, Python 3 e FreeCAD 1.1. `cad/tools/fc.sh` procura `freecadcmd` em `$FREECADCMD`, no `PATH`, na montagem do AppImage aberto ou em `~/Applications/squashfs-root/usr/bin/freecadcmd`. Se necessário, aponte `FREECADCMD` para o binário da instalação local.

## Checagens locais

Da raiz do repositório:

```bash
make check                           # saída 0 e RESULTADO: OK
make check-tudo                      # inclui espessura de parede; saída 0 e RESULTADO: OK
make peca P=focus_pointer            # inspeciona validade, volume e caixa da peça isolada
make peca P=motors F=nema17          # inspeciona uma função específica
make peca P=cabeceira A="{'end_r_out': 3.0}"  # testa um valor sem editar P
V=1 make check                       # mostra a saída completa
```

Ao alterar `cad/parts/`, confira primeiro a peça correspondente com `make peca P=<módulo>` e depois rode `make check` na montagem. Use `make check-tudo` quando precisar medir paredes; a primeira execução pode ser mais lenta até preencher o cache.

`make check` e `make check-tudo` trabalham em `build/` (`PCB_OUT`) e gravam o relatório completo em `build/checagem.md`. Não alteram o modelo oficial, a BOM nem `docs/checagem.md`. Use os resultados numéricos para validar geometria; só solicite imagem da GUI quando o usuário quiser vê-la.

`FC_NO_CACHE=1` ignora o cache de geometria; `make limpar` **apaga** `build/` e `.cache/`, ambos ignorados pelo Git.

## Inspecionar um grupo na GUI

```bash
make grupo G=base                # gera build/grupos/base.FCStd
make grupo G=mesa CTX=1          # inclui o restante da máquina transparente
make grupo G=mesa CTX=base,fixacoes  # contexto só dos grupos listados
make grupo G=mesa/carro          # um subgrupo do Y
```

Os grupos são `base` (`G_Frame`), `mesa` (`G_Stage`), `lsu` (`G_LSU`) e `fixacoes` (`G_Fix`). A `mesa` tem subgrupos (`mesa/mesa`, `mesa/carro`, `mesa/porca`, `mesa/guias`, `mesa/acionamento`, `mesa/fimcurso`); o arquivo extraído mantém as subpastas e usa `_` no lugar de `/` (`abrir("mesa/carro")` resolve isso). Para abrir o resultado no console Python da GUI:

```python
exec(open("/home/gustavo/apps/pcb-laser/cad/tools/cores.py").read())
abrir("base")
```

Para inspecionar a montagem completa, rode `make check` e use `abrir("mvp")`. A função `abrir()` fecha e reabre a cópia de `build/`, aplicando as propriedades `Cor`, `Transparencia` e `Oculto`. Para aplicar essas propriedades apenas ao documento já ativo na GUI, use `colorir()`.

## Regenerar arquivos oficiais

Só regenere quando a entrega pedir atualização dos artefatos oficiais. Não edite à mão `docs/bom_v2.md`, `docs/checagem.md` ou os CSVs de `cad/gerados/`.

1. Na GUI do FreeCAD (console Python ou MCP `execute_code`), execute `exec(open("/home/gustavo/apps/pcb-laser/cad/gen_mvp.py").read())`, ajustando o caminho se o checkout estiver em outro local.
2. Da raiz, rode `cad/checar.sh` para atualizar o relatório oficial.

A GUI preserva as cores no `cad/mvp.FCStd`. A alternativa `make oficial` regrava os arquivos oficiais **sem cores**: só use com a GUI fechada e avise o usuário.
