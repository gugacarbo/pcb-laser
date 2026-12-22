"""Confere os suportes do motor do polígono e do laser (rotor_laser.py); roda no `make check`.

Contatos, colisões, feixes livres, curso da mira e acesso das chaves. Sai com 1 se falhar.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import apoios_opticos as ao  # noqa: E402
import base_optica as bo  # noqa: E402
import espelho_fundo as ef  # noqa: E402
import lsu_brother as lb  # noqa: E402
import rotor_laser as rl  # noqa: E402
from _comum import cyl, malha_fechada, moved, params  # noqa: E402

falhas = 0


def confere(ok, texto):
    global falhas
    falhas += not ok
    print(("ok  " if ok else "✗   ") + texto)


def _perto(a, b):
    p, q = a.bounding_box(), b.bounding_box()
    return all(getattr(p.min, e) <= getattr(q.max, e) and getattr(q.min, e) <= getattr(p.max, e) for e in "XYZ")


def vol(a, b):
    if not _perto(a, b):
        return 0.0
    r = a.intersect(b)
    return sum(s.volume for s in r.solids()) if r else 0.0


def encosta(a, b, texto):
    confere(a.distance_to(b) < 0.01 and vol(a, b) < 0.01, texto)


K = rl.RL
g = params().derivadas()
base = bo.parts()[0][1]
lsu = {nm: s for nm, s, *_ in lb.brother_parts(params().P["scan_len"], g["lsu_d"])[0]
       if not nm.startswith(("LSU_Case", "LSU_Lid", "LSU_FlatCable"))}
feixes = {nm: s for nm, s in lsu.items() if nm.startswith("Beam_")}
opticas = {nm: s for nm, s in lsu.items() if nm not in feixes}
novas = {nm: s for nm, s, _ in rl.pecas()}
vizinhas = {nm: s for nm, s, _ in ao.parts() + ef.parts()}
placa, carro, chapa = (novas[n] for n in ("LSU_RotorMount_Plate_print", "LSU_LaserMount_Carriage_print", "LSU_LaserMount_Strap"))
modulo = opticas["LSU_LD405_Module"]
for nm, s in (("placa do motor", placa), ("carro do laser", carro), ("chapa", chapa)):
    confere(s.is_valid and len(s.solids()) == 1 and malha_fechada(s), f"{nm}: um sólido válido, malha fechada")

# contatos
for x, y in [(s * x, y) for x, y in (K["rot_frente"], K["rot_tras"]) for s in (-1, 1)]:
    anel = cyl(3.4, 0.02, (x, y, K["z_rotor"] - 0.01)).cut(cyl(2.1, 0.02, (x, y, K["z_rotor"] - 0.01)))
    confere(abs(vol(anel, base) - anel.volume / 2) < 0.02 and abs(vol(anel, placa) - anel.volume / 2) < 0.02,
            f"placa do motor: assento inteiro em x={x:+.1f}, y={y:.0f}")
encosta(placa, opticas["LSU_MotorPCB"], "motor: assenta nos ressaltos da placa")
encosta(carro, modulo, "laser: módulo encosta no V")
encosta(chapa, modulo, "laser: a chapa aperta o módulo")

# colisões (os insertos entram no plástico; os parafusos, nos insertos)
LIVRE = {("Insert", "base"), ("Insert", "Plate"), ("Insert", "Carriage"), ("Insert", "Scr")}


def permitido(a, b):
    return any((p in a and q in b) or (p in b and q in a) for p, q in LIVRE)


resto = {"base": base, **opticas, **vizinhas}
nomes = list(novas)
bate = [(a, b) for a in nomes for b, s in resto.items() if not permitido(a, b) and vol(novas[a], s) > 0.01]
bate += [(a, b) for j, a in enumerate(nomes) for b in nomes[j + 1:] if not permitido(a, b) and vol(novas[a], novas[b]) > 0.01]
bate += [(a, "base") for a in opticas if vol(opticas[a], base) > 0.01]
confere(not bate, f"sem colisão {bate or ''}")
for f, s in feixes.items():
    b = [nm for nm, q in {"base": base, **novas}.items() if vol(s, q) > 0.01]
    confere(not b, f"{f} livre {b or ''}")

# curso da mira: ±1 mm de altura e ±1° de inclinação, contra tudo o que fica parado
parados = {"base": base, "placa": placa, **vizinhas, **{n: s for n, s in opticas.items() if "LD405" not in n and n != "LSU_Laser405"},
           **{n: s for n, s in novas.items() if "RotorMount" in n}}
movel = {"carro": carro, "chapa": chapa, "módulo": modulo}
for texto, mexe in [(f"altura {a:+.0f} mm", lambda s, a=a: moved(s, 0, 0, a)) for a in (-1, 1)] + \
                   [(f"inclinação {a:+.0f}°", lambda s, a=a: rl.girado(s, a)) for a in (-1, 1)]:
    b = [(m, n) for m, s in movel.items() for n, q in parados.items() if vol(mexe(s), q) > 0.01]
    confere(not b, f"mira: {texto} sem bater {b or ''}")

# chave Allen 2,5 (Ø3 com folga) reta por cima de cada parafuso que se mexe depois de montado
tudo = {**resto, **novas}
chaves = [("mira", x, y, 37.0) for x, y in K["mira"]] + \
         [("placa do motor", s * x, y, 39.0) for x, y in (K["rot_frente"], K["rot_tras"]) for s in (-1, 1)]
chaves += [(f"garra {i}", s * L["scr"][0], L["scr"][1], L["garra_z"] + ao.AP["spring_l"] + 4.0) for i, L in ao.LENTES.items() for s in (-1, 1)]
for nm, x, y, z in chaves:
    c = cyl(1.5, 60.0, (x, y, z))
    b = [n for n, s in tudo.items() if vol(c, s) > 0.01]
    confere(not b, f"chave no parafuso ({nm}, x={x:+.1f}, y={y:.1f}) {b or ''}")
print("RESULTADO:", f"FALHOU ({falhas})" if falhas else "OK")
sys.exit(1 if falhas else 0)
