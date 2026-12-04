"""Medidor de foco: dois ponteiros vermelhos (650 nm) que convergem no plano focal (ESBOÇO).

Sob a chapa do berço só sobram ~10 mm até a placa (a LSU foca a ~18 mm da janela), pouco para
um ponteiro inclinado rente à varredura. Mas o fundo da carcaça sobe para o fundo da LSU, e a
partir de y ≈ 157 sobram mais de 13 mm entre a chapa e ele. O medidor fica ali, sob a LSU: o
bloco ocupa uma janela da chapa (a parte da frente dele, com os módulos), preso por uma lingueta
sob a chapa, atrás da janela, e os feixes descem pela janela até a placa. A mesa é plana e corre
nos varões, então a altura do topo da placa ali vale para a linha de varredura. Só mede com a
mesa recuada (a placa precisa estar sob o ponto, y = 167).

Dois módulos laser Ø6 (ponto, 5 mW) a ±45° no plano XZ miram o mesmo ponto, no topo da placa
quando ela está no foco:
    - placa no foco: um ponto só;
    - fora do foco: dois pontos separados por 2·Δz·tan 45° = 2·Δz (0,1 mm de erro -> 0,2 mm).
Não precisa de referência (nem de acender o 405), e 650 nm não sensibiliza o dry film.

Calibração (uma vez, depois de acertar os calços da LSU): grave a escala de exposição, ache
a altura de melhor foco, ponha uma placa nessa altura e ajuste os módulos até os pontos se
juntarem. Cada módulo fica num berço Ø9 com pivô Ø6,3 atrás (entra por trás, pelo chanfro de
cima) e, na frente, 2 parafusos sem cabeça M3 a 90° (um pela face da frente, um pelo chanfro de
baixo) contra um O-ring, como na mira de um ponteiro.

Referencial local: x absoluto da máquina, y = 0 na borda de trás da janela da chapa (y < 0 para
frente), z = 0 no fundo da chapa (z negativo para baixo). `ht` = fundo da chapa -> plano focal,
calculado no gen_mvp.
"""
import math

import FreeCAD as App
import Part

from ._util import placed
from .ld405 import din912

V = App.Vector

FP = dict(
    x_c=0.0,                    # x do ponto de convergência
    y_t=-14.0,                  # y do ponto de convergência (à frente da borda de trás da janela)
    ht=9.9,                     # fundo da chapa -> plano focal (sobrescrito pelo gen_mvp)
    ang=45.0,                   # inclinação de cada módulo em relação à vertical
    mod_d=6.0, mod_l=12.0,      # módulo laser 650 nm Ø6 (ponto)
    d_exit=15.0,                # ponto de convergência -> boca do módulo (ao longo do feixe)
    cav_d=9.0, cav_l=8.0,       # berço de ajuste na frente (folga p/ ±~7°)
    piv_d=6.3,                  # pivô atrás (justo)
    adj_at=4.5,                 # parafusos de mira: a partir da boca do módulo
    oring_at=1.0, oring=(3.74, 0.74),  # O-ring 6 x 1,5 (NBR) na ponta do módulo: raio médio, raio da seção
    blk=(-28.0, 28.0, -24.0, -1.0, -6.0, 14.0),   # bloco da frente: x0, x1, y0, y1, z0, z1
    tongue=(-20.0, 20.0, 14.0, 6.0),              # lingueta sob a chapa: x0, x1, y1, espessura
    screws=((-12.0, 8.0), (12.0, 8.0)),           # M3 x 6 de baixo, rosca M3 na chapa
    screw_cb=(6.4, 3.2),
    back_wall=1.0,              # traseira do módulo -> chanfro de cima (o pivô atravessa)
    front_wall=2.0,             # parede entre o rebaixo em V e o berço de ajuste
    notch_y1=-4.0,
    chamfer=9.0,                # chanfro de baixo e de fora: distância do eixo do módulo (na direção do parafuso)              # o V vai da face da frente até aqui (atrás fica uma nervura)
)


def _box(x0, x1, y0, y1, z0, z1):
    return Part.makeBox(x1 - x0, y1 - y0, z1 - z0, V(x0, y0, z0))


def _frame(d, s):
    """Para o módulo do lado s (±1): alvo, u (do módulo para o alvo) e base perpendicular."""
    a = math.radians(d["ang"])
    tgt = V(d["x_c"], d["y_t"], -d["ht"])
    u = V(-s * math.sin(a), 0, -math.cos(a))            # desce e vai para o centro
    out_dn = V(s * math.cos(a), 0, -math.sin(a))        # perpendicular a u: para fora e para baixo
    return tgt, u, out_dn


def _cyl(r, p0, p1):
    v = p1 - p0
    return Part.makeCylinder(r, v.Length, p0, v)


def adj_dirs(d, s):
    """Direções dos 2 parafusos de mira, perpendiculares ao módulo e a 90° entre si: frente
    (-Y, sai na face da frente) e para fora/baixo (sai perpendicular no chanfro de baixo). O
    O-ring em volta do módulo empurra de volta (faz a mola)."""
    _, u, od = _frame(d, s)
    return [V(0, -1, 0), od]


def parts(d=None):
    d = dict(FP, **(d or {}))
    x0, x1, y0, y1, z0, z1 = d["blk"]
    blk = _box(x0, x1, y0, y1, z0, z1)
    tx0, tx1, ty1, tt = d["tongue"]
    blk = blk.fuse(_box(tx0, tx1, y1 - 0.5, ty1, -tt, 0))

    # rebaixo em V sob os módulos: faces perpendiculares aos feixes, a `front_wall` do berço
    a_ = math.radians(d["ang"])
    tn = d["d_exit"] - 2.0 - d["front_wall"]
    zb = z0 - 0.1
    hx = (tn - math.cos(a_) * (zb + d["ht"])) / math.sin(a_)
    xc = d["x_c"]
    tri = Part.Face(Part.makePolygon([V(xc - hx, y0 - 1, zb), V(xc + hx, y0 - 1, zb),
                                      V(xc, y0 - 1, tn / math.cos(a_) - d["ht"]), V(xc - hx, y0 - 1, zb)]))
    blk = blk.cut(tri.extrude(V(0, d["notch_y1"] - y0 + 1, 0)))

    mods, rays, dots, rings = [], [], [], []
    de, ml = d["d_exit"], d["mod_l"]
    for s in (-1, 1):
        tgt, u, _ = _frame(d, s)
        p = lambda t: tgt - u * t                                       # noqa: E731  (t: distância do alvo)
        # berço de ajuste (frente) + pivô (atrás) + fio
        blk = blk.cut(_cyl(d["cav_d"] / 2, p(de - 2.0), p(de + d["cav_l"])))
        # chanfro de 45° na quina de cima e de fora, perpendicular ao módulo: o pivô atravessa até
        # ele (o módulo entra por trás e o fio sai reto)
        yv = V(0, 1, 0)
        tb = de + ml + d["back_wall"]
        blk = blk.cut(placed(Part.makeBox(200, y1 - y0 + 1, 100, V(-100, y0 - 1 - tgt.y, 0)), p(tb),
                             yv.cross(-u), yv, -u))
        blk = blk.cut(_cyl(d["piv_d"] / 2, p(de + d["cav_l"] - 0.1), p(tb + 1.0)))
        # saída do feixe
        blk = blk.cut(_cyl(2.0, p(0.0), p(de)))
        # 2 parafusos M3 sem cabeça (rosca no plástico: furo Ø2,5)
        c = p(de + d["adj_at"])
        # chanfro de 45° na quina de baixo e de fora: o parafuso de baixo sai quase perpendicular
        _, _, od = _frame(d, s)
        cut = placed(Part.makeBox(200, y1 - y0 + 1, 100, V(-100, y0 - 1 - c.y, 0)), c + od * d["chamfer"],
                     yv.cross(od), yv, od)
        blk = blk.cut(cut)
        for w in adj_dirs(d, s):
            blk = blk.cut(_cyl(1.25, c, c + w * 30.0))

        mod = _cyl(d["mod_d"] / 2, p(de), p(de + ml))
        lens = _cyl(d["mod_d"] / 2 - 0.8, p(de - 0.3), p(de))
        mods.append(mod)
        dots.append(lens)
        rays.append(_cyl(0.4, p(0.0), p(de)))
        oc, (orr, ort) = p(de + d["oring_at"]), d["oring"]
        rings.append(Part.makeTorus(orr, ort, oc, -u))

    cbd, cbh = d["screw_cb"]
    scr = []
    for x, y in d["screws"]:
        blk = blk.cut(Part.makeCylinder(1.7, tt, V(x, y, -tt)))
        blk = blk.cut(Part.makeCylinder(cbd / 2, cbh, V(x, y, -tt)))
        s_ = din912(6.0).copy()
        s_.rotate(V(0, 0, 0), V(1, 0, 0), 180)
        s_.translate(V(x, y, -tt + cbh))
        scr.append(s_)
    blk = blk.removeSplitter()

    # parafusos de mira (M3x8 sem cabeça), só a posição, encostando no módulo
    grubs = []
    for s in (-1, 1):
        tgt, u, _ = _frame(d, s)
        c = tgt - u * (de + d["adj_at"])
        for w in adj_dirs(d, s):
            grubs.append(_cyl(1.5, c + w * (d["mod_d"] / 2 + 0.05), c + w * (d["mod_d"] / 2 + 8.05)))

    tgt = V(d["x_c"], d["y_t"], -d["ht"])
    spot = Part.makeCylinder(1.0, 0.05, tgt)
    return [
        ("FocusPtr_Block_print", blk, "print2"),
        ("FocusPtr_Laser650", Part.makeCompound(mods), "brass"),
        ("FocusPtr_Lens", Part.makeCompound(dots), "glass"),
        ("FocusPtr_ORing_6x1_5", Part.makeCompound(rings), "black"),
        ("FocusPtr_Grub_M3x8_DIN916", Part.makeCompound(grubs), "black"),
        ("FocusPtr_Scr_M3x6_DIN912", Part.makeCompound(scr), "steel"),
        ("Beam_FocusPtr", Part.makeCompound(rays + [spot]), "red"),
    ]
