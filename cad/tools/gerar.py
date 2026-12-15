"""Roda o cad/gen_mvp.py sem interface e imprime um resumo de uma linha (tempo e cache).

Use pelo make (make modelo / make oficial). Com PCB_OUT definido grava em PCB_OUT/.
"""
import os
import sys
import time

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
t0 = time.time()
g = {"__name__": "__main__", "__file__": os.path.join(CAD, "gen_mvp.py")}
exec(open(os.path.join(CAD, "gen_mvp.py")).read(), g)
st = sys.modules["parts._cache"].STATS if "parts._cache" in sys.modules else {}
print(f"==> modelo em {g['DOC_PATH']}  ({time.time() - t0:.1f} s; cache round_edges: "
      f"{st.get('hit', 0)} hit, {st.get('miss', 0)} miss, {st.get('skip', 0)} sem cache)")
