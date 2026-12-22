"""Suportes do motor do polígono (LSU_RotorMount_*) e do laser de 405 nm (LSU_LaserMount_*) na base óptica.

A base (`base_optica.py`) leva só os assentos com insertos; as duas peças impressas saem por cima, para dar
acesso à lente 2 e ao espelho final e para que só elas mudem quando a peça real for medida:

- placa do motor: plana, vazada sob o motor, em 4 assentos. Calços sob ela acertam a altura do polígono;
- carro do laser: o módulo Ø12 deita num V de 90°, preso por uma chapa de alumínio que também dissipa.
  Três M3 com mola contra a base acertam a altura e a inclinação. O feixe vai direto (-X) à face do polígono.

A furação do motor (`motor_furos`) e o módulo do laser são ESTIMADOS: conferir na peça.
Frame da base óptica (o de `lsu_brother.brother_parts`, sem a inclinação TILT).
"""
import math
import sys

from _comum import V, box, chanfra, compound, cyl, extrude, moved, poly_arred, poly_face, rotated, round_edges
from fasteners import din912, washer_din125
from ld405 import spring

RL = dict(
    ins_d=4.0, ins_l=4.0,         # inserto M3 x 4: furo e comprimento
    furo=1.7,                     # raio de passagem do M3
    # placa do motor
    z_rotor=26.0, placa_t=9.0,    # topo dos assentos na base e espessura da placa
    rot_frente=(40.5, -8.0),      # assentos (±x, y): colunas sobre a barra da frente...
    rot_tras=(52.2, 35.0),        # ...e ressaltos nas paredes inclinadas
    motor_furos=((30.0, -17.0), (30.0, 21.0)),   # furos do motor (±x, y): ESTIMADOS
    motor_r=4.5,                  # ressalto sob cada furo do motor
    vao=(23.0, -11.0, 15.0),      # abertura sob o motor: meia-largura, y0, y1
    # carro do laser
    z_laser=22.0,                 # topo dos assentos na base
    mira=((53.5, -8.0), (80.0, -8.0), (80.0, 20.5)),   # 3 parafusos com mola
    spring_l=6.0,                 # vão base -> carro = mola Ø5 x 8 montada
    carro_t=5.0,                  # placa do carro
    berco_w=8.0, berco_h=4.0,     # bloco do V: meia-largura e altura acima da placa
    fenda_x=47.5, fenda_l=6.5,    # moldura da fenda: início e comprimento em X
    fenda_folga=0.2,              # chapa da fenda no rasgo
    chapa_x=70.3, chapa_dy=9.5,   # parafusos da chapa que prende o módulo
    chapa_t=3.0, orelha_r=4.4,
)


def _ld():
    import ld405
    import lsu_brother as lb
    return dict(lb.BR, **ld405.LD), lb.Z0


def eixo_laser(d, z0):
    """(y, z) do eixo do feixe do laser."""
    return d["poly"][0] + d["ld_off"], d["poly"][1] + z0


def _suave(s, raio, ch, livre=lambda p, n: False, nome=""):
    s, f1 = round_edges(s, V(0, 0, 1), raio)
    s, f2 = chanfra(s, lambda p, n: 0.0 if livre(p, n) else ch)
    if f1 or f2:
        print(f"⚠ {nome}: suavização não aplicada {f1} {f2}", file=sys.stderr)
    return s


# ------------------------------------------------------------------ na base
def base_rotor(z_bot, k=RL):
    """Assentos do lado +X da placa do motor (a base espelha): (coluna da frente, ressalto de trás)."""
    x, y = k["rot_frente"]
    xt, yt = k["rot_tras"]
    return (box(10.0, 10.0, k["z_rotor"] - z_bot, (x - 5.0, y - 5.0, z_bot)),
            cyl(5.0, k["z_rotor"] - z_bot, (xt, yt, z_bot)))


def base_laser(z_bot, k=RL):
    """Assentos do carro do laser (só no lado +X): três colunas; as de fora ligadas por baixo."""
    z = k["z_laser"]
    (xa, ya), (xb, yb), (xc, yc) = k["mira"]
    fora = [box(10.0, 10.0, z - z_bot, (xb - 5.0, yb - 5.0, z_bot)),
            box(xb + 5.0 - 66.0, 10.0, 10.0, (66.0, yb - 5.0, z_bot)),
            box(8.0, yc - yb, 5.0, (xb - 3.0, yb, z_bot)),
            box(xc + 5.0 - 70.0, 10.0, z - z_bot, (70.0, yc - 5.0, z_bot))]
    raio = lambda p, c: 3.0 if p.X > 74.0 else 0.0                          # noqa: E731
    fora = _suave(fora[0].fuse(*fora[1:]).clean(), raio, 0.8,
                  lambda p, n: n.Z < 0 or p.Z < z - 0.1 or p.X < 74.0, "colunas do laser")
    perto = _suave(box(10.0, 10.0, z - z_bot - 2.0, (xa - 5.0, ya - 5.0, z_bot + 2.0)), lambda p, c: 3.0, 0.8,
                   lambda p, n: n.Z < 0, "coluna do laser")
    return [perto, fora]


def base_corta(k=RL):
    """Furos dos insertos."""
    r, h = k["ins_d"] / 2, k["ins_l"] + 3.5
    zr, zl = k["z_rotor"], k["z_laser"]
    out = [cyl(r, h, (s * x, y, zr - h)) for x, y in (k["rot_frente"], k["rot_tras"]) for s in (-1, 1)]
    return out + [cyl(r, h, (x, y, zl - h)) for x, y in k["mira"]]


# ------------------------------------------------------------------ placa do motor
def placa_motor(z_motor, k=RL):
    """LSU_RotorMount_Plate_print. Plana: imprime como montada, sem suporte. z_motor: fundo da placa do motor."""
    t = k["placa_t"]
    xf, yf = k["rot_frente"]
    xt, yt = k["rot_tras"]
    # contorno do lado +X, da frente para trás
    meia = [((35.0, -22.0), 3.0), ((35.0, yf - 5.0), 2.0), ((xf + 5.0, yf - 5.0), 3.0), ((xf + 5.0, yf + 5.0), 3.0),
            ((35.0, 9.0), 6.0), ((35.0, 17.0), 6.0), ((xt + 5.0, yt - 6.5), 4.0), ((xt + 5.0, yt + 5.0), 4.0),
            ((xt - 6.0, yt + 5.0), 4.0), ((29.0, 27.0), 6.0)]
    pts = meia + [((-x, y), r) for (x, y), r in reversed(meia)]
    f = poly_arred([p for p, _ in pts], [r for _, r in pts])
    s, f1 = chanfra(extrude(f, (0, 0, t)), lambda p, n: 0.8 if n.Z > 0 else 0.5)
    if f1:
        print(f"⚠ placa do motor: chanfros não aplicados {f1}", file=sys.stderr)
    w, y0, y1 = k["vao"]
    v = poly_arred([(-w, y0), (w, y0), (w, y1), (-w, y1)], [8.0] * 4)
    s = moved(s.cut(moved(extrude(v, (0, 0, t + 2.0)), 0, 0, -1.0)), 0, 0, k["z_rotor"])
    motor = [(sx * x, y) for x, y in k["motor_furos"] for sx in (-1, 1)]
    zb = k["z_rotor"] + t
    s = s.fuse(*[cyl(k["motor_r"], z_motor - zb + 1.0, (x, y, zb - 1.0)) for x, y in motor])
    s = s.cut(*[cyl(k["ins_d"] / 2, 30.0, (x, y, zb - 20.0)) for x, y in motor],
              *[cyl(k["furo"], 30.0, (sx * x, y, zb - 20.0)) for x, y in (k["rot_frente"], k["rot_tras"]) for sx in (-1, 1)])
    return s.clean()


# ------------------------------------------------------------------ carro do laser
def _modulo_x(d, k=RL):
    """(x da chapa da fenda, x da frente do módulo, x do fundo)."""
    m = d["ld"]
    xs = k["fenda_x"] + (k["fenda_l"] - m["slit_t"]) / 2
    x0 = k["fenda_x"] + k["fenda_l"] + 1.0 + m["cell_out"]
    return xs, x0, x0 + m["mod_l"]


def carro(d, z0, k=RL):
    """LSU_LaserMount_Carriage_print. Imprime como montado, sem suporte."""
    ya, za = eixo_laser(d, z0)
    r = d["ld"]["mod_d"] / 2
    zb = k["z_laser"] + k["spring_l"]
    zt = zb + k["carro_t"]
    xs, xm0, xm1 = _modulo_x(d, k)
    (x1, y1), (x2, y2), (x3, y3) = k["mira"]
    w, x0 = k["berco_w"], k["fenda_x"]
    pts = [((x0, y1 - 5.0), 3.0), ((x1 + 5.0, y1 - 5.0), 3.0), ((x1 + 9.0, ya - w - 1.0), 5.0), ((x2 - 9.0, ya - w - 1.0), 5.0),
           ((x2 - 5.0, y2 - 5.0), 3.0), ((x2 + 5.0, y2 - 5.0), 3.0), ((x2 + 5.0, ya - w), 0.0), ((xm1, ya - w), 0.0),
           ((xm1, ya + w), 0.0), ((x3 + 5.0, ya + w), 0.0), ((x3 + 5.0, y3 + 5.0), 3.0), ((x3 - 5.0, y3 + 5.0), 3.0),
           ((x3 - 5.0, ya + w + 3.0), 2.0), ((x0, ya + w + 3.0), 3.0)]
    if xm1 < x2 + 5.5:                                # carro termina nas colunas de trás: contorno reto
        pts = [p for p in pts if p[1] > 0]
    s = extrude(poly_arred([p for p, _ in pts], [q for _, q in pts]), (0, 0, k["carro_t"]))
    s, f1 = chanfra(s, lambda p, n: 0.5)
    if f1:
        print(f"⚠ carro do laser: chanfros não aplicados {f1}", file=sys.stderr)
    s = moved(s, 0, 0, zb)
    # bloco do V, orelhas da chapa e moldura da fenda
    z_v = zt + k["berco_h"]
    cx, cy = k["chapa_x"], k["chapa_dy"]
    s = s.fuse(box(xm1 - xm0, 2 * w, z_v - zt + 1.0, (xm0, ya - w, zt - 1.0)),
               *[cyl(k["orelha_r"], z_v - zb, (cx, ya + q * cy, zb)) for q in (-1, 1)],
               box(k["fenda_l"], 22.0, za + 4.0 - zt + 1.0, (x0, ya - 11.0, zt - 1.0)))
    ap = za - r * math.sqrt(2)                        # vértice do V, aparado num fundo plano
    h = z_v + 1.0 - ap
    s = s.cut(extrude(poly_face([(xm0 - 0.5, ya - h, z_v + 1.0), (xm0 - 0.5, ya + h, z_v + 1.0), (xm0 - 0.5, ya + 1.0, ap + 1.0),
                                 (xm0 - 0.5, ya - 1.0, ap + 1.0)]), (xm1 - xm0 + 1.0, 0, 0)))
    m = d["ld"]
    rs = m["slit_t"] + k["fenda_folga"]
    s = s.cut(box(k["fenda_l"] + 2.0, 10.0, 30.0, (x0 - 1.0, ya - 5.0, zt + 2.0)),
              box(rs, 15.0 + 2 * k["fenda_folga"], 30.0, (xs - k["fenda_folga"] / 2, ya - 7.5 - k["fenda_folga"], zt + 1.0)))
    s = s.cut(*[cyl(k["ins_d"] / 2, k["ins_l"] + 1.5, (cx, ya + q * cy, z_v - k["ins_l"] - 1.5)) for q in (-1, 1)],
              *[cyl(k["furo"], 20.0, (x, y, zb - 5.0)) for x, y in k["mira"]])
    return s.clean()


def chapa(d, z0, k=RL):
    """LSU_LaserMount_Strap: chapa de alumínio de 3 mm em T; prende o módulo no V e dissipa."""
    ya, za = eixo_laser(d, z0)
    _, _, xm1 = _modulo_x(d, k)
    cx, cy, r = k["chapa_x"], k["chapa_dy"], k["orelha_r"]
    e = cy + 4.0
    pts = [(cx - 5, -e), (cx + 5, -e), (cx + 5, -8), (xm1 - 1, -8), (xm1 - 1, 8), (cx + 5, 8), (cx + 5, e), (cx - 5, e)]
    f = poly_arred([(x, ya + y) for x, y in pts], [2.0] * len(pts))
    s = moved(extrude(f, (0, 0, k["chapa_t"])), 0, 0, za + d["ld"]["mod_d"] / 2)
    return s.cut(*[cyl(k["furo"], 60.0, (cx, ya + q * cy, 0)) for q in (-1, 1)])


# ------------------------------------------------------------------ conjunto
def _inserto(k):
    return cyl(2.3, k["ins_l"], (0, 0, -k["ins_l"])).cut(cyl(1.5, k["ins_l"], (0, 0, -k["ins_l"])))


def _varios(s, pos):
    return compound([moved(s, *p) for p in pos])


def pecas(d=None, k=RL):
    """[(nome, forma, cor)] no frame da base."""
    base, z0 = _ld()
    d = dict(base, **(d or {}))
    ya, za = eixo_laser(d, z0)
    aw = washer_din125(3.0)
    t = aw.bounding_box().size.Z
    ins = _inserto(k)
    z_motor = d["motor_pcb"][2] + z0 - 1.6            # fundo da placa do motor
    sr = [(s * x, y) for x, y in (k["rot_frente"], k["rot_tras"]) for s in (-1, 1)]
    sm = [(s * x, y) for x, y in k["motor_furos"] for s in (-1, 1)]
    zr, zp = k["z_rotor"], k["z_rotor"] + k["placa_t"]
    zl = k["z_laser"]
    zc = zl + k["spring_l"] + k["carro_t"]
    zv, zs = zc + k["berco_h"], za + d["ld"]["mod_d"] / 2 + k["chapa_t"]
    sc = [(k["chapa_x"], ya + q * k["chapa_dy"]) for q in (-1, 1)]
    r, l = "LSU_RotorMount_", "LSU_LaserMount_"
    return [
        (r + "Plate_print", placa_motor(z_motor, k), "print2"),
        (r + "Insert_M3x4", _varios(ins, [(x, y, zr) for x, y in sr] + [(x, y, z_motor) for x, y in sm]), "brass"),
        (r + "Scr_M3x16_DIN912", _varios(din912(3.0, 16.0), [(x, y, zp + t) for x, y in sr]), "steel"),
        (r + "Scr_M3x6_DIN912", _varios(din912(3.0, 6.0), [(x, y, z_motor + 1.6 + t) for x, y in sm]), "steel"),
        (r + "Washer_M3_DIN125", _varios(aw, [(x, y, zp) for x, y in sr] + [(x, y, z_motor + 1.6) for x, y in sm]), "steel"),
        (l + "Carriage_print", carro(d, z0, k), "print2"),
        (l + "Strap", chapa(d, z0, k), "alu"),
        (l + "Insert_M3x4", _varios(ins, [(x, y, zl) for x, y in k["mira"]] + [(x, y, zv) for x, y in sc]), "brass"),
        (l + "Scr_M3x16_DIN912", _varios(din912(3.0, 16.0), [(x, y, zc + t) for x, y in k["mira"]] + [(x, y, zs + t) for x, y in sc]), "steel"),
        (l + "Washer_M3_DIN125", _varios(aw, [(x, y, zc) for x, y in k["mira"]] + [(x, y, zs) for x, y in sc]), "steel"),
        (l + "Spring_5x8", _varios(spring(5.0, 0.5, k["spring_l"], 5.0), [(x, y, zl) for x, y in k["mira"]]), "steel"),
    ]


def girado(s, graus, k=RL):
    """Inclina o carro em torno do eixo Y que passa pelo parafuso de mira da frente."""
    x, _ = k["mira"][0]
    return rotated(s, (0, 1, 0), graus, (x, 0, k["z_laser"] + k["spring_l"]))


def parts(d=None):
    import base_optica as bo
    return [(nm, bo._tilt(s), c) for nm, s, c in pecas(d)]
