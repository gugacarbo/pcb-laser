#!/usr/bin/env bash
# Roda cad/checks.py no FreeCAD sem interface.  Uso: cad/checar.sh [--gerar]
#   --gerar  roda o gen_mvp.py antes (regrava cad/mvp.FCStd e a BOM; se o mvp estiver
#            aberto na GUI, recarregue-o lá depois). ATENÇÃO: gerado sem interface, o
#            mvp.FCStd fica sem cores e com tudo oculto. Para ter cores, gere na GUI:
#            exec(open("/home/gustavo/apps/pcb-laser/cad/gen_mvp.py").read())
#            e rode cad/checar.sh sem --gerar.
# Acha o freecadcmd em: $FREECADCMD, no PATH, no AppImage montado pela GUI aberta ou num
# AppImage extraído em ~/Applications/squashfs-root.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
[[ "${1:-}" == "--gerar" ]] && export CHECKS_GERAR=1
cmd="${FREECADCMD:-}"
[[ -z "$cmd" ]] && cmd="$(command -v freecadcmd || true)"
[[ -z "$cmd" ]] && cmd="$(ls -d /tmp/.mount_FreeCA*/usr/bin/freecadcmd 2>/dev/null | head -1 || true)"
[[ -z "$cmd" && -x "$HOME/Applications/squashfs-root/usr/bin/freecadcmd" ]] && cmd="$HOME/Applications/squashfs-root/usr/bin/freecadcmd"
if [[ -z "$cmd" ]]; then
  echo "freecadcmd não encontrado. Abra o FreeCAD (o AppImage monta o freecadcmd) ou extraia o AppImage:" >&2
  echo "  cd ~/Applications && ./FreeCAD_*.AppImage --appimage-extract" >&2
  exit 2
fi
out="$("$cmd" -c "exec(open('$here/checks.py').read())" 2>&1 | grep -v -E '^(NOTICE|FreeCAD is free)|Importing project|Postprocessing|^[[:space:]]*\(' || true)"
echo "$out"
grep -q "^RESULTADO: OK" <<<"$out"
