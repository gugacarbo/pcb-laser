"""Roda o cad/gen_mvp.py sem interface e imprime um resumo de uma linha (tempo e cache).

Use pelo make (make modelo / make oficial). Com PCB_OUT definido grava em PCB_OUT/.
"""
import os
import sys
import time

CAD = "/home/gustavo/apps/pcb-laser/cad"
t0 = time.time()
g = {"__name__": "__main__"}
exec(open(os.path.join(CAD, "gen_mvp.py")).read(), g)
st = sys.modules["parts._cache"].STATS if "parts._cache" in sys.modules else {}
print(f"==> modelo em {g['DOC_PATH']}  ({time.time() - t0:.1f} s; cache round_edges: "
      f"{st.get('hit', 0)} hit, {st.get('miss', 0)} miss, {st.get('skip', 0)} sem cache)")
