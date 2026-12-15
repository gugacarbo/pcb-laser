#!/usr/bin/env bash
# Roda um script Python no freecadcmd (sem interface).  Uso: cad/tools/fc.sh [-q] script.py
#   -q  resumo: só erros (✗), avisos (⚠), linhas "RESULTADO"/"==>" e tracebacks.
# Sai com 1 se houver traceback ou "RESULTADO: FALHOU".
# Acha o freecadcmd em: $FREECADCMD, no PATH, no AppImage montado pela GUI aberta ou num
# AppImage extraído em ~/Applications/squashfs-root e, por fim, no próprio AppImage em
# ~/Applications/FreeCAD_1.1*.AppImage (versão fixada: FreeCAD 1.1; outra versão gera aviso).
set -uo pipefail
quiet=0
[[ "${1:-}" == "-q" ]] && { quiet=1; shift; }
script="$(realpath "$1")"
export PCB_ROOT="${PCB_ROOT:-$(cd "$(dirname "$0")/../.." && pwd)}"
cmd="${FREECADCMD:-}"
[[ -z "$cmd" ]] && cmd="$(command -v freecadcmd || true)"
[[ -z "$cmd" ]] && cmd="$(ls -d /tmp/.mount_FreeCA*/usr/bin/freecadcmd 2>/dev/null | head -1 || true)"
[[ -z "$cmd" && -x "$HOME/Applications/squashfs-root/usr/bin/freecadcmd" ]] && cmd="$HOME/Applications/squashfs-root/usr/bin/freecadcmd"
pre=()
if [[ -z "$cmd" ]]; then
  img="$(ls -d "$HOME"/Applications/FreeCAD_1.1*.AppImage 2>/dev/null | sort -V | tail -1 || true)"
  [[ -n "$img" ]] && { cmd="$img"; pre=(freecadcmd); }
fi
if [[ -z "$cmd" ]]; then
  echo "freecadcmd não encontrado. Abra o FreeCAD (o AppImage monta o freecadcmd) ou extraia o AppImage:" >&2
  echo "  cd ~/Applications && ./FreeCAD_*.AppImage --appimage-extract" >&2
  exit 2
fi
ver="import FreeCAD as _A; _v=_A.Version(); print('⚠ FreeCAD %s.%s: o projeto é fixado em 1.1' % tuple(_v[:2])) if tuple(_v[:2]) != ('1', '1') else None; del _A, _v"
out="$("$cmd" "${pre[@]}" -c "$ver; __file__='$script'; exec(open(__file__).read())" 2>&1 | sed 's/\x1b\[[0-9;]*m//g' | grep -v -E '^(NOTICE|FreeCAD is free)|Importing project|Postprocessing|^[[:space:]]*\(|\*\*\*|Step File Name|WorkSession' | grep -v -E '^[[:space:]]*$' || true)"
crash=0
grep -q -E '^Traceback|Exception while processing file|^[A-Za-z]*Error:' <<<"$out" && crash=1
if [[ $quiet == 1 && $crash == 0 ]]; then
  grep -E '✗|⚠|RESULTADO|^==>' <<<"$out" || true
else
  echo "$out"
fi
[[ $crash == 1 ]] && exit 1
grep -q "^RESULTADO: FALHOU" <<<"$out" && exit 1
exit 0
