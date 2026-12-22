"""Confere o suporte ajustável do espelho do fundo (espelho_fundo.py); roda no `make check`.

Contato nas três esferas, folga em todo o curso do ajuste (±CURSO), retirada por trás, feixes
livres e resolução do parafuso. Sai com 1 se falhar.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import base_optica as bo  # noqa: E402
import espelho_fundo as ef  # noqa: E402
import lsu_brother as lb  # noqa: E402
from _comum import malha_fechada, moved, params  # noqa: E402

CURSO = 2.0                       # graus, para cada lado
FOLGA = 0.3                       # mm, mínimo entre o que gira e a base
falhas = 0


def confere(ok, texto):
    global falhas
    falhas += not ok
    print(("ok  " if ok else "✗   ") + texto)


def vol(a, b):
    r = a.intersect(b)
    return sum(s.volume for s in r.solids()) if r else 0.0


g = params().derivadas()
yb, k = bo.Y_BACK, ef.MM
Cb, n, up = bo.espelho_fundo_ref(lb.BR)
base = bo.parts()[0][1]
lsu = {nm: s for nm, s, *_ in lb.brother_parts(params().P["scan_len"], g["lsu_d"])[0]}
mov = {nm.replace("LSU_MirrorMount_", ""): s for nm, s, _ in ef.moveis(Cb, n, up, yb)}
fix = {nm.replace("LSU_MirrorMount_", ""): s for nm, s, _ in ef.fixos(yb)}
sup, esp = mov["Carrier_print"], lsu["LSU_BackMirror"]

confere(base.is_valid and len(base.solids()) == 1, "base: um sólido válido")
confere(sup.is_valid and len(sup.solids()) == 1 and malha_fechada(sup), "suporte: um sólido válido, malha fechada")
for b in mov["Balls_6mm_top"].solids():
    confere(base.distance_to(b) < 0.01 and vol(base, b) < 0.01, f"esfera do alto x={b.center().X:+.0f}: encosta na base sem entrar")
confere(mov["Adj_M3x12_DIN912"].distance_to(fix["Balls_6mm_low"]) < 0.01, "parafuso de ajuste encosta na esfera de baixo")
confere(vol(sup, esp) < 0.01 and sup.distance_to(esp) < 0.01, "espelho assenta no suporte sem entrar")
for a in (-CURSO, -CURSO / 2, 0.0, CURSO / 2, CURSO):
    d = min(base.distance_to(ef.girado(s, a, yb)) for s in (sup, esp))
    confere(d >= FOLGA, f"giro {a:+.1f}°: folga para a base {d:.2f} mm")
    v = sum(vol(ef.girado(sup, a, yb), fix[f]) for f in ("Scr_M3x20_DIN912", "Balls_6mm_low"))
    confere(v < 0.01, f"giro {a:+.1f}°: suporte livre dos parafusos com mola e da esfera de baixo")
for y in (1, 3, 6, 10, 20):
    confere(max(vol(base, moved(s, 0, y, 0)) for s in (sup, esp)) < 0.01, f"sai por trás: {y} mm sem bater")
for f in ("Beam_Fan_1", "Beam_Fan_2"):
    confere(max(vol(lsu[f], s) for s in (base, sup)) < 0.01, f"{f} livre")
outros = [nm for nm, s in lsu.items() if nm.startswith(("LSU_LD405", "LSU_Laser405", "LSU_Lens", "LSU_Fold", "LSU_FinalMirror"))
          and vol(s, sup) > 0.01]
confere(not outros, f"suporte livre das outras ópticas {outros or ''}")
volta = math.degrees(math.atan(0.5 / ef.alavanca()))
desvio = 2 * math.radians(volta) * (Cb - bo._path(lb.BR)["l2"]).length
confere(desvio / 12 <= 0.12, f"ajuste: 1 volta = {volta:.2f}° = {desvio:.2f} mm na lente 2; 1/12 de volta = {desvio / 12:.2f} mm")
print("RESULTADO:", f"FALHOU ({falhas})" if falhas else "OK")
sys.exit(1 if falhas else 0)
