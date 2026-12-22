"""Mostra a LSU_BaseOptica_print com o suporte do espelho do fundo, as garras, o motor, o laser e as ópticas (build123d) no Yet Another CAD Viewer, com recarga automática.

    uv run python cad/b123d/ver.py      # abre http://localhost:32323 ; CTRL+C encerra

Ao salvar `cad/b123d/base_optica.py`, `espelho_fundo.py`, `apoios_opticos.py`, `rotor_laser.py`, `ld405.py` ou `cad/b123d/lsu_brother.py`, a peça é regerada e o
visualizador atualiza sozinho. Se a geração falhar, o erro é impresso e a última versão continua.
"""
import importlib
import os
import sys
import time
import traceback

from build123d import Color
from yacv_server import show

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import base_optica  # noqa: E402

VIGIADOS = [os.path.join(AQUI, "base_optica.py"), os.path.join(AQUI, "espelho_fundo.py"), os.path.join(AQUI, "apoios_opticos.py"),
            os.path.join(AQUI, "lsu_brother.py"), os.path.join(AQUI, "rotor_laser.py"), os.path.join(AQUI, "ld405.py")]


def _mtimes():
    return [os.path.getmtime(p) for p in VIGIADOS]


CORES = dict(print=(0.95, 0.75, 0.10), print2=(0.20, 0.50, 0.90), steel=(0.45, 0.47, 0.50), brass=(0.80, 0.60, 0.25),
             mirror=(0.75, 0.90, 1.00), glass=(0.55, 0.85, 0.65),
             alu=(0.75, 0.77, 0.80), pcb=(0.10, 0.45, 0.20), black=(0.12, 0.12, 0.12), beam=(0.55, 0.20, 0.95))


def _mostrar(mod):
    t0 = time.time()
    d = mod.lb.brother_parts(150.0)[0]
    opticas = [(nm, sh, ck) for nm, sh, ck, _ in d
               if nm in ("LSU_BackMirror", "LSU_Lens1", "LSU_Lens2", "LSU_FinalMirror", "LSU_MotorPCB", "LSU_PolygonMotor",
                         "LSU_Polygon", "LSU_Laser405", "Beam_LD", "Beam_Fan_1") or nm.startswith("LSU_LD405_")]
    pecas = mod.parts() + mod.ef.parts() + mod.ao.parts() + mod.rl.parts() + opticas
    for _, forma, cor in pecas:
        forma.color = Color(*CORES.get(cor, (0.7, 0.7, 0.7)))
    show(*[forma for _, forma, _ in pecas], names=[nome for nome, _, _ in pecas])   # de uma vez: show() limpa a cena
    for nome, forma, _ in pecas:
        print(f"{time.strftime('%H:%M:%S')} {nome}: vol={forma.volume:.1f} mm³", flush=True)
    print(f"{len(pecas)} peças em {time.time() - t0:.1f} s", flush=True)


_mostrar(base_optica)
print("Visualizador em http://localhost:32323 com recarga automática (CTRL+C para sair)", flush=True)
vistos = _mtimes()
try:
    while True:
        time.sleep(0.5)
        agora = _mtimes()
        if agora == vistos:
            continue
        vistos = agora
        try:
            for m in ("lsu_brother", "ld405", "espelho_fundo", "apoios_opticos", "rotor_laser"):
                sys.modules.pop(m, None)
            base_optica = importlib.reload(base_optica)
            _mostrar(base_optica)
        except Exception:
            traceback.print_exc()
            print("✗ geração falhou; mantendo a versão anterior", flush=True)
except KeyboardInterrupt:
    pass
