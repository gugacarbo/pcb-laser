"""Confere os apoios das lentes e do espelho final (apoios_opticos.py); roda no `make check`.

Contato em cada ressalto, filete, calço e garra; lente que entra e sai por cima; colisões; feixes
livres. Sai com 1 se falhar.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import apoios_opticos as ao  # noqa: E402
import base_optica as bo  # noqa: E402
import espelho_fundo as ef  # noqa: E402
import lsu_brother as lb  # noqa: E402
from _comum import malha_fechada, moved, params  # noqa: E402

falhas = 0


def confere(ok, texto):
    global falhas
    falhas += not ok
    print(("ok  " if ok else "✗   ") + texto)


def vol(a, b):
    r = a.intersect(b)
    return sum(s.volume for s in r.solids()) if r else 0.0


g = params().derivadas()
refs, fm = bo.refs_opticas()
base = bo.parts()[0][1]
lsu = {nm: s for nm, s, *_ in lb.brother_parts(params().P["scan_len"], g["lsu_d"])[0]}
pecas = {nm: s for nm, s, _ in ao.pecas(refs)}
garras = {nm: s for nm, s in pecas.items() if nm.endswith("_print")}
espelho = {nm: s for nm, s, _ in ef.parts()}
calcos = pecas["LSU_LensShim_0p3"].solids()
pads = ao.base_soma(refs, fm)
confere(base.is_valid and len(base.solids()) == 1, "base: um sólido válido")
confere(malha_fechada(base), "base: a malha do STL fecha")
for nm, s in garras.items():
    confere(s.is_valid and len(s.solids()) == 1 and malha_fechada(s), f"{nm}: um sólido válido, malha fechada")

# contatos: 3 ressaltos + 2 filetes por lente e 3 ressaltos do espelho final (ordem de base_soma)
for i, bloco in ((1, pads[:5]), (2, pads[5:10])):
    lente = lsu[f"LSU_Lens{i}"]
    confere(vol(base, lente) < 0.01, f"lente {i}: não entra na base")
    for n, p in enumerate(bloco):
        filete = n in (2, 4)
        x = p.center().X
        alvo = lente if i == 1 or not filete else min(calcos, key=lambda c: abs(c.center().X - x))
        confere(p.distance_to(alvo) < 0.01 and vol(p, base) > 0.999 * p.volume,
                f"lente {i}: {'filete' if filete else 'ressalto'} x={x:+.0f} encosta {'no calço' if alvo is not lente else 'na lente'}")
    for lado in "LR":
        s = garras[f"LSU_LensClamp_{i}{lado}_print"]
        confere(s.distance_to(lente) < 0.01 and vol(s, lente) < 0.01, f"garra {i}{lado}: encosta na quina da lente")
        confere(s.distance_to(base) < 0.01 and vol(s, base) < 0.01, f"garra {i}{lado}: calcanhar na base, sem entrar")
    u = refs[i]["up"]
    pior = max(vol(base, moved(lente, 0, u.Y * a, u.Z * a)) for a in (1, 2, 4, 6, 8, 12, 16))
    confere(pior < 0.01, f"lente {i}: entra e sai pelo rasgo sem bater")
for c in calcos:
    confere(c.distance_to(lsu["LSU_Lens2"]) < 0.01 and vol(c, lsu["LSU_Lens2"]) < 0.01, f"calço x={c.center().X:+.0f} encosta na lente 2")
mir = lsu["LSU_FinalMirror"]
for p in pads[10:]:
    confere(p.distance_to(mir) < 0.01 and vol(p, base) > 0.999 * p.volume, f"espelho final: ressalto x={p.center().X:+.0f}")
confere(vol(base, mir) < 0.01, "espelho final: não entra na base")
u = fm["up"]
confere(max(vol(s, moved(mir, 0, u.Y * a, u.Z * a)) for a in (0.5, 1, 2, 4, 8, 12) for s in (base, *garras.values())) < 0.01,
        "espelho final: sai para cima, rente aos ressaltos, sem bater (garras montadas)")

# colisões das peças novas entre si e com o resto
ok_par = {("LSU_LensClamp_Insert_M3x4", "base"), ("LSU_LensClamp_Insert_M3x4", "LSU_LensClamp_Scr_M3x16_DIN912")}
opticas = {nm: s for nm, s in lsu.items() if not nm.startswith(("LSU_Case", "LSU_Lid", "LSU_FlatCable", "Beam_"))}
resto = {"base": base, **opticas, **espelho}
nomes = list(pecas)
bate = [(a, b) for a in nomes for b, s in resto.items() if (a, b) not in ok_par and vol(pecas[a], s) > 0.01]
bate += [(a, b) for j, a in enumerate(nomes) for b in nomes[j + 1:]
         if (a, b) not in ok_par and vol(pecas[a], pecas[b]) > 0.01]
confere(not bate, f"garras, ferragens e calços sem colisão {bate or ''}")
for f in ("Beam_LD", "Beam_Fan_1", "Beam_Fan_2"):
    b = [nm for nm, s in {"base": base, **pecas}.items() if vol(lsu[f], s) > 0.01]
    confere(not b, f"{f} livre {b or ''}")
print("RESULTADO:", f"FALHOU ({falhas})" if falhas else "OK")
sys.exit(1 if falhas else 0)
