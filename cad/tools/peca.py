"""Gera UMA peça/módulo isolado e mostra validade, volume e caixa (sem montar a máquina).

    make peca P=focus_pointer              # chama focus_pointer.parts() de cad/b123d/
    make peca P=motors F=nema17            # chama motors.nema17()
    make peca P=linear_motion F=t8_screw A="100"   # argumentos posicionais (Python)
    ANTIGA=1 make peca P=base_optica      # a versão FreeCAD de cad/parts/

A função pode devolver uma forma, uma lista de formas ou uma lista de (nome, forma, ...).
Exporta build/pecas/<P>_<F>.step para abrir no FreeCAD.
"""
import importlib
import os
import sys
import time

import Part

def _pcb_raiz():
    """Raiz do repo: $PCB_ROOT; senão sobe de __file__ (na GUI, defina-o antes do exec) ou da pasta atual."""
    for d in (os.environ.get("PCB_ROOT"),
              os.path.dirname(os.path.abspath(globals()["__file__"])) if "__file__" in globals() else None,
              os.getcwd()):
        while d:
            if os.path.isfile(os.path.join(d, "AGENTS.md")) and os.path.isdir(os.path.join(d, "cad")):
                return d
            d = None if os.path.dirname(d) == d else os.path.dirname(d)
    raise RuntimeError("raiz do pcb-laser não encontrada: defina PCB_ROOT ou __file__ antes do exec")


CAD = os.path.join(_pcb_raiz(), "cad")
sys.path.insert(0, CAD)
mod_name, fn_name = os.environ["PECA"], os.environ.get("FUNC") or "parts"
args = eval("(" + os.environ.get("ARGS", "") + ",)") if os.environ.get("ARGS") else ()
t0 = time.time()
if os.environ.get("ANTIGA"):
    mod = importlib.import_module("parts." + mod_name)
else:
    mod = importlib.import_module("ponte").modulo(mod_name)
res = getattr(mod, fn_name)(*args)

items = []
if isinstance(res, Part.Shape):
    items = [(fn_name, res)]
elif isinstance(res, (list, tuple)) and len(res) == 2 and isinstance(res[0], Part.Shape) and not isinstance(res[1], Part.Shape):
    items = [(fn_name, res[0])]                        # (forma, extra), ex.: round_edges
else:
    for i, r in enumerate(res):
        if isinstance(r, Part.Shape):
            items.append((f"{fn_name}[{i}]", r))
        elif isinstance(r, (list, tuple)):
            nm = next((x for x in r if isinstance(x, str)), f"{fn_name}[{i}]")
            sh = next((x for x in r if isinstance(x, Part.Shape)), None)
            if sh is not None:
                items.append((nm, sh))

bad = 0
for nm, s in items:
    bb = s.BoundBox
    ok = s.isValid() and not s.isNull()
    bad += not ok
    print(f"  {'ok' if ok else '✗ '}  {nm:32s} sólidos={len(s.Solids):2d}  vol={s.Volume:10.1f} mm³  "
          f"caixa={bb.XLength:.1f} x {bb.YLength:.1f} x {bb.ZLength:.1f}  "
          f"z={bb.ZMin:.1f}..{bb.ZMax:.1f}")
out = os.path.join(os.path.dirname(CAD), "build", "pecas")
os.makedirs(out, exist_ok=True)
step = os.path.join(out, f"{mod_name}_{fn_name}.step")
Part.makeCompound([s for _, s in items]).exportStep(step)
print(f"==> {len(items)} forma(s), {bad} inválida(s), {time.time() - t0:.1f} s  ->  {os.path.relpath(step, os.path.dirname(CAD))}")
if bad:
    print("RESULTADO: FALHOU")
