#!/usr/bin/env bash
# Roda cad/checks.py no FreeCAD sem interface.  Uso: cad/checar.sh [--gerar]
#   --gerar  roda o gen_mvp.py antes (regrava cad/mvp.FCStd e a BOM; se o mvp estiver
#            aberto na GUI, recarregue-o lá depois). ATENÇÃO: gerado sem interface, o
#            mvp.FCStd fica sem cores e com tudo oculto. Para ter cores, gere na GUI:
#            exec(open("/home/gustavo/apps/pcb-laser/cad/gen_mvp.py").read())
#            e rode cad/checar.sh sem --gerar.
# O freecadcmd é achado por cad/tools/fc.sh. Para o ciclo do dia a dia, prefira o Makefile (make help).
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
[[ "${1:-}" == "--gerar" ]] && export CHECKS_GERAR=1
"$here/tools/fc.sh" "$here/checks.py"
