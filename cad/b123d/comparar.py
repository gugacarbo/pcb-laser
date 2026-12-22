"""Compara a LSU_BaseOptica_print do build123d com a do FreeCAD (STEP de `make peca P=base_optica`).

    ANTIGA=1 make peca P=base_optica                       # gera build/pecas/base_optica_parts.step (FreeCAD)
    uv run python cad/b123d/comparar.py           # gera a versão build123d e compara

Critério: volume, caixa envolvente, contagem topológica e volume da diferença booleana
(A − B e B − A) abaixo da tolerância. Sai com 1 se não bater.
"""
import os
import sys

from build123d import import_step

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import base_optica  # noqa: E402

TOL_VOL = 1e-3      # mm³ (diferença booleana e de volume)
TOL_BB = 1e-6       # mm

ref = os.path.join(base_optica.RAIZ, "build", "pecas", "base_optica_parts.step")
if not os.path.isfile(ref):
    sys.exit(f"falta {ref}: rode antes `ANTIGA=1 make peca P=base_optica`")
fc = import_step(ref).solids()[0]
b3 = base_optica.parts()[0][1].solids()[0]

ok = True
print(f"{'':14}{'FreeCAD':>14}{'build123d':>14}{'diferença':>12}")
def linha(nome, a, b, tol, fmt="{:14.4f}"):
    global ok
    dif = abs(a - b)
    bom = dif <= tol
    ok &= bom
    print(f"{nome:14}" + fmt.format(a) + fmt.format(b) + f"{dif:12.2e} {'ok' if bom else '✗'}")

linha("volume mm³", fc.volume, b3.volume, TOL_VOL)
linha("área mm²", fc.area, b3.area, 1e-2)
ba, bb = fc.bounding_box(), b3.bounding_box()
for eixo in "XYZ":
    linha(f"{eixo} min", getattr(ba.min, eixo), getattr(bb.min, eixo), TOL_BB)
    linha(f"{eixo} max", getattr(ba.max, eixo), getattr(bb.max, eixo), TOL_BB)
for nome, f in (("faces", "faces"), ("arestas", "edges"), ("vértices", "vertices")):
    linha(nome, len(getattr(fc, f)()), len(getattr(b3, f)()), 0, "{:14d}")
a_b = sum(s.volume for s in (fc - b3).solids())
b_a = sum(s.volume for s in (b3 - fc).solids())
linha("FC − b123d", a_b, 0.0, TOL_VOL)
linha("b123d − FC", b_a, 0.0, TOL_VOL)
comum = sum(s.volume for s in (fc & b3).solids())
linha("interseção", comum, fc.volume, TOL_VOL)
print("RESULTADO:", "OK" if ok else "FALHOU")
sys.exit(0 if ok else 1)
