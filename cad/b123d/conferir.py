"""Confere os módulos build123d contra a referência do FreeCAD (referencia_fc.py).

    uv run python cad/b123d/conferir.py fasteners            # um módulo (ou vários)
    uv run python cad/b123d/conferir.py fasteners din912_m3  # módulo + casos

Compara números, textos e, por forma: validade, nº de sólidos, volume, área, caixa, centro de
massa e diferença booleana (A−B e B−A). Nº de faces diferente é só aviso. Sai com 1 se falhar.
"""
import importlib
import json
import os
import sys
import time
import traceback

from build123d import Shape, Vector, import_brep

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _comum import RAIZ, params  # noqa: E402
from casos import CASOS, achatar  # noqa: E402

REL, TOL_BB, MAX_FACES_BOOL = 1e-5, 1e-3, 600


def _vol(x):
    if x is None:
        return 0.0
    return sum(abs(s.volume) for s in (x.solids() if hasattr(x, "solids") else x))


def formas(a, b):
    """(erros, avisos) entre a referência `a` e a nova `b`."""
    er, av = [], []
    sa, sb = a.solids(), b.solids()
    if not b.is_valid:
        (er if a.is_valid else av).append("forma inválida")
    if len(sa) != len(sb):
        er.append(f"sólidos {len(sa)} -> {len(sb)}")
    va, vb = _vol(a), _vol(b)
    tol = max(1e-3, REL * va)
    if abs(va - vb) > tol:
        er.append(f"volume {va:.4f} -> {vb:.4f}")
    aa, ab = sum(f.area for f in a.faces()), sum(f.area for f in b.faces())
    if abs(aa - ab) > max(1e-2, 1e-4 * aa):
        er.append(f"área {aa:.4f} -> {ab:.4f}")
    ba, bb = a.bounding_box(), b.bounding_box()
    for q in ("min", "max"):
        if (getattr(ba, q) - getattr(bb, q)).length > TOL_BB:
            er.append(f"caixa.{q} {tuple(getattr(ba, q))} -> {tuple(getattr(bb, q))}")
    na, nb = len(a.faces()), len(b.faces())
    if na != nb:
        av.append(f"faces {na} -> {nb}")
    if sa and sb and not er:
        if max(na, nb) > MAX_FACES_BOOL:
            av.append("booleana pulada (muitas faces)")
        else:
            try:                                       # sólido a sólido (compounds podem se sobrepor)
                resto = list(sb)
                dif = 0.0
                for s in sa:
                    par = min(resto, key=lambda t: (t.center() - s.center()).length + abs(t.volume - s.volume))
                    resto.remove(par)
                    dif += _vol(s - par) + _vol(par - s)
                if dif > max(1e-2, 10 * tol):
                    er.append(f"diferença booleana {dif:.4f} mm³")
            except Exception as e:
                av.append(f"booleana falhou: {e}")
    return er, av


def main(argv):
    mods = [a for a in argv if a in CASOS] or list(CASOS)
    filtro = [a for a in argv if a not in CASOS]
    mp = params()
    P, g = mp.P, mp.derivadas()
    import lsu_brother as lb
    import mesa
    F = mesa.furos(P, g)
    ruins = 0
    for mod in mods:
        try:
            m = importlib.import_module(mod)
        except Exception:
            print(f"✗ {mod}: não importa: {traceback.format_exc().strip().splitlines()[-1]}")
            ruins += 1
            continue
        for caso, expr in CASOS[mod].items():
            if filtro and caso not in filtro:
                continue
            pasta = os.path.join(RAIZ, "build", "ref123d", mod)
            t0, er, av = time.time(), [], []
            try:
                with open(os.path.join(pasta, caso + ".json")) as f:
                    ref = json.load(f)
                r = achatar(eval(expr, dict(m=m, P=P, g=g, BR=lb.BR, Z0=lb.Z0, V=Vector, F=F)),
                            lambda x: isinstance(x, Shape), lambda x: isinstance(x, Vector))
                if [t for t, _ in ref] != [t for t, _ in r]:
                    er.append(f"estrutura do retorno difere: {len(ref)} itens {[t for t, _ in ref][:12]} -> {len(r)} {[t for t, _ in r][:12]}")
                nome = ""
                for i, ((t, a), (_, b)) in enumerate(zip(ref, r) if not er else ()):
                    if t == "txt":
                        nome = b
                        if a != b:
                            er.append(f"[{i}] texto {a!r} -> {b!r}")
                    elif t == "num":
                        if abs(a - b) > 1e-4:
                            er.append(f"[{i}] número {a} -> {b}")
                    else:
                        e2, a2 = formas(import_brep(os.path.join(pasta, a)), b)
                        er += [f"[{i} {nome}] {x}" for x in e2]
                        av += [f"[{i} {nome}] {x}" for x in a2]
            except Exception:
                er.append(traceback.format_exc().strip())
            ruins += bool(er)
            print(f"{'✗' if er else 'ok'} {mod}.{caso} ({time.time() - t0:.1f} s)", flush=True)
            for x in er:
                print("    ✗", x)
            for x in av:
                print("    ⚠", x)
    print("RESULTADO:", "FALHOU" if ruins else "OK")
    return 1 if ruins else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
