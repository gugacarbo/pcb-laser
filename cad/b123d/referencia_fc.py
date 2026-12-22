"""Grava as formas de referência do FreeCAD em build/ref123d/<módulo>/<caso>.{json,NN.brep}.

    cad/tools/fc.sh cad/b123d/referencia_fc.py          # todos; MODS=a,b limita
"""
import importlib
import json
import os
import shutil
import sys
import time
import traceback

import FreeCAD as App
import Part

RAIZ = os.environ["PCB_ROOT"]
sys.path[:0] = [os.path.join(RAIZ, "cad"), os.path.join(RAIZ, "cad", "b123d")]
import mvp_params  # noqa: E402
from casos import CASOS, achatar  # noqa: E402

from parts import lsu_brother as lb, mesa  # noqa: E402

P, g = mvp_params.P, mvp_params.derivadas()
falhas = 0
for mod in [m for m in os.environ.get("MODS", "").split(",") if m] or CASOS:
    m = importlib.import_module("parts." + mod)
    pasta = os.path.join(RAIZ, "build", "ref123d", mod)
    shutil.rmtree(pasta, ignore_errors=True)
    os.makedirs(pasta)
    for caso, expr in CASOS[mod].items():
        t0 = time.time()
        try:
            r = eval(expr, dict(m=m, P=P, g=g, BR=lb.BR, Z0=lb.Z0, V=App.Vector, F=mesa.furos(P, g)))
        except Exception:
            falhas += 1
            print(f"✗ {mod}.{caso}: " + traceback.format_exc().strip().splitlines()[-1])
            continue
        itens = []
        for i, (t, v) in enumerate(achatar(r, lambda x: isinstance(x, Part.Shape), lambda x: isinstance(x, App.Vector))):
            if t == "forma":
                arq = f"{caso}.{i:03d}.brep"
                v.exportBrep(os.path.join(pasta, arq))
                v = arq
            itens.append([t, v])
        with open(os.path.join(pasta, caso + ".json"), "w") as f:
            json.dump(itens, f)
        print(f"{mod}.{caso}: {sum(t == 'forma' for t, _ in itens)} forma(s) {time.time() - t0:.1f} s")
print("RESULTADO: " + ("FALHOU" if falhas else "OK"))
