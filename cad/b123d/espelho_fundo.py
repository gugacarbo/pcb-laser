"""Suporte ajustável do espelho do fundo (LSU_MirrorMount_*), preso atrás da LSU_BaseOptica_print.

O erro de ângulo deste espelho dobra na reflexão e desloca o feixe na lente 2 (±0,05–0,1 mm de
tolerância), mais do que a impressão garante. Por isso ele é colado num suporte à parte, apoiado em
três esferas de aço Ø6 (acoplamento cinemático, sem folga nem esforço):

- duas no alto, coladas no suporte: uma assenta num cone, a outra num rasgo em V da base. A linha
  entre elas é o eixo de giro (paralelo a X);
- uma embaixo, colada na base: a ponta do parafuso de ajuste M3 encosta nela.

Dois M3 com mola puxam o suporte contra a base, dentro do triângulo das esferas. Uma volta do ajuste
(0,5 mm) gira o espelho atan(0,5 / alavanca) ≈ 0,7°; a contraporca trava. O conjunto entra e sai por trás.

Frame da base óptica (o de `lsu_brother.brother_parts`, sem a inclinação TILT).
"""
import math
import sys

from build123d import Solid

from _comum import V, box, chanfra, compound, cone, cyl, extrude, moved, poly_arred, poly_face, rotated
from fasteners import din912, nut_din934, washer_din125
from ld405 import spring

MM = dict(
    ball_d=6.0,                   # esferas de aço
    ball_x=28.0, ball_z=49.5,     # esferas do eixo de giro: ±x e altura
    ball_out=1.5,                 # centro delas para trás da face da base
    gap=2.0,                      # vão entre a base e o suporte (curso do ajuste)
    plate_t=6.0,                  # espessura do suporte
    adj_z=8.5,                    # altura do parafuso de ajuste; alavanca = ball_z - adj_z
    adj_ball_in=2.0,              # centro da esfera de baixo para dentro da face da base
    pull_x=10.0, pull_z=26.0,     # parafusos com mola (dentro do triângulo das esferas)
    ins_d=4.0, ins_l=4.0,         # inserto M3 x 4: furo e comprimento (o furo passa um pouco)
    half_w=37.0, z_top=55.0,      # suporte: meia-largura e topo
    pad=0.5,                      # altura dos 3 ressaltos de colagem do espelho
    mir_t=2.0, mir_h=8.0,         # espelho
    open_x=38.5, open_y=64.5, open_z=(30.5, 43.4),   # janela da base por onde o espelho entra
    beam_y=63.0,                  # frente da viga de cima da base (leva o cone e o V)
    nose_w=14.0, nose_mid=12.0,   # nariz do suporte atrás dos ressaltos: pontas e meio
    wall_t=6.0, rib_w=9.0,        # parede traseira da base e nervuras atrás dos insertos
    spring_l=6.0,                 # mola Ø5 x 8 montada (2 mm comprimida: ~2,7 N cada)
)


def alavanca(k=MM):
    return k["ball_z"] - k["adj_z"]


def _esfera(r, p):
    return moved(Solid.make_sphere(r), *p)


def _assento(x, y_face, k):
    """Centro da esfera do alto."""
    return V(x, y_face + k["ball_out"], k["ball_z"])


def base_soma(y_face, x_rear, z_bot, z_tampo, k=MM):
    """Sólidos a somar na base: parede traseira com nervuras (molas e ajuste) e viga de cima (cone e V)."""
    y0, z1, zt = k["open_y"], k["open_z"][0], k["z_top"]
    prof = y_face - y0
    out = [box(2 * x_rear, k["wall_t"], z1 - z_bot, (-x_rear, y_face - k["wall_t"], z_bot))]
    w = k["rib_w"]
    for x in (-k["pull_x"], k["pull_x"]):
        out.append(box(w, prof, z1 - z_bot, (x - w / 2, y0, z_bot)))
    out.append(box(2 * k["pull_x"], prof, k["adj_z"] + 5.0 - z_bot, (-k["pull_x"], y0, z_bot)))
    out.append(box(2 * x_rear - 6.0, prof, 5.0, (3.0 - x_rear, y0, z_bot)))        # aba no pé, por dentro
    # viga: cheia entre o cone e o V, com as pontas descendo a 45° até a torre
    xc, zb = k["ball_x"] + 7.0, k["open_z"][1]
    dz = min(zt - z_tampo + 1.0, x_rear - xc)
    out.append(extrude(poly_face([(-x_rear, k["beam_y"], zb), (x_rear, k["beam_y"], zb), (x_rear, k["beam_y"], zt - dz),
                                  (xc, k["beam_y"], zt), (-xc, k["beam_y"], zt), (-x_rear, k["beam_y"], zt - dz)]),
                       (0, y_face - k["beam_y"], 0)))
    return out


def base_corta(y_face, k=MM):
    """Cortes na base: janela do espelho, cone, V, berço da esfera de baixo e furos dos insertos."""
    z0, z1 = k["open_z"]
    out = [box(2 * k["open_x"], y_face + 1.0 - k["open_y"], z1 - z0, (-k["open_x"], k["open_y"], z0))]
    c = _assento(-k["ball_x"], y_face, k)
    prof = k["ball_d"] / 2 * math.sqrt(2)              # centro -> vértice do cone/V de 90°
    out.append(cone(0.0, prof + 1.0, prof + 1.0, (c.X, c.Y - prof, c.Z), (0, 1, 0)))
    c = _assento(k["ball_x"], y_face, k)
    h = prof + 1.0
    out.append(extrude(poly_face([(c.X - 6.0, c.Y - prof, c.Z), (c.X - 6.0, c.Y + 1.0, c.Z - h),
                                  (c.X - 6.0, c.Y + 1.0, c.Z + h)]), (12.0, 0, 0)))
    r = k["ball_d"] / 2
    fundo = y_face - k["adj_ball_in"] - r
    out.append(cyl(r + 0.05, 20.0, (0, fundo, k["adj_z"]), (0, 1, 0)))
    for s in (-1, 1):
        out.append(cyl(k["ins_d"] / 2, 20.0, (s * k["pull_x"], y_face - k["ins_l"] - 2.0, k["pull_z"]), (0, 1, 0)))
    return out


def _no_espelho(Cb, n, up, k):
    """Função (x, n, up) -> mundo; n = 0 na face refletora, positivo para o lado do feixe."""
    return lambda x, a, b: Cb + V(x, 0, 0) + n * a + up * b


def _chapa(y0, y1, z_nariz, k):
    """Chapa do suporte: larga em cima (esferas e espelho), afinando até o parafuso de ajuste."""
    w, zt = k["half_w"], k["z_top"]
    meia = [((14.0, zt - 8.0), 4.0), ((21.0, zt), 3.0), ((w - 1.0, zt), 3.0), ((w, zt - 5.0), 0.0), ((w, z_nariz[0]), 1.5),
            ((29.0, z_nariz[0]), 6.0), ((15.0, 21.0), 6.0), ((7.5, k["adj_z"] - 5.5), 3.0)]
    pts = meia + [((-x, z), r) for (x, z), r in reversed(meia)]
    f = poly_arred([p for p, _ in pts], [r for _, r in pts])
    # local: Z = 0 na mesa de impressão (costas do suporte), Z = espessura na frente
    t = y1 - y0
    livre = lambda p: abs(p.X) > 30.0 and p.Y < z_nariz[1] + 9.0        # noqa: E731  ali o nariz nasce rente
    s, falhas = chanfra(extrude(f, (0, 0, t)), lambda p, n: 0.5 if p.Z < 0.1 else 0.0 if livre(p) else 0.8)
    if falhas:
        print(f"⚠ suporte do espelho: chanfros não aplicados {falhas}", file=sys.stderr)
    return moved(rotated(s, (1, 0, 0), 90), 0, y1, 0)


def suporte(Cb, n, up, y_face, k=MM):
    """LSU_MirrorMount_Carrier_print. Imprime deitado, com as costas na mesa e o espelho para cima."""
    q = _no_espelho(Cb, n, up, k)
    y0, y1 = y_face + k["gap"], y_face + k["gap"] + k["plate_t"]
    w = k["half_w"]
    back = -k["mir_t"] - k["pad"]                      # face do nariz
    h2 = k["mir_h"] / 2
    a, b = q(0, back, -h2 - 2.5), q(0, back, h2)
    s = _chapa(y0, y1, (a.Z, b.Z), k)
    # nariz só atrás dos ressaltos: duas pontas e o meio; entre eles a chapa fica à vista
    lados = [(-w, -w + k["nose_w"]), (-k["nose_mid"] / 2, k["nose_mid"] / 2), (w - k["nose_w"], w)]
    for x0, x1 in lados:
        s = s.fuse(extrude(poly_face([(x0, a.Y, a.Z), (x0, b.Y, b.Z), (x0, y0 + 1.0, b.Z), (x0, y0 + 1.0, a.Z)]),
                           (x1 - x0, 0, 0)))
    # apoio de baixo do espelho, só nas pontas (fora do feixe, |x| <= 29)
    for x0 in (-w, w - 4.0):
        s = s.fuse(extrude(poly_face([q(x0, back - 0.5, -h2 - 2.5), q(x0, -0.3, -h2 - 2.5),
                                      q(x0, -0.3, -h2), q(x0, back - 0.5, -h2)]), (4.0, 0, 0)))
    # 3 ressaltos: o espelho assenta neles e a cola preenche o vão
    for x, u in ((-28.0, -1.5), (28.0, -1.5), (0.0, 1.5)):
        s = s.fuse(cyl(2.5, k["pad"] + 0.5, q(x, back - 0.5, u), n))
    for sx in (-1, 1):
        s = s.cut(_esfera(k["ball_d"] / 2 + 0.05, _assento(sx * k["ball_x"], y_face, k)))
        s = s.cut(cyl(1.8, 30.0, (sx * k["pull_x"], y0 - 1.0, k["pull_z"]), (0, 1, 0)))
    z = k["adj_z"]
    s = s.cut(cyl(1.7, 30.0, (0, y0 - 1.0, z), (0, 1, 0)))
    s = s.cut(cyl(k["ins_d"] / 2, 20.0, (0, y1 - k["ins_l"] - 0.5, z), (0, 1, 0)))
    return s.clean()


def _para_tras(s, x, y, z):
    """Peça com eixo +Z (cabeça) -> eixo +Y, na posição dada."""
    return moved(rotated(s, (1, 0, 0), -90), x, y, z)


def _inserto(k):
    return cyl(2.3, k["ins_l"], (0, 0, -k["ins_l"])).cut(cyl(1.5, k["ins_l"], (0, 0, -k["ins_l"])))


def moveis(Cb, n, up, y_face, k=MM):
    """Peças que giram com o ajuste: suporte, esferas do alto, inserto, parafuso e contraporca."""
    y1 = y_face + k["gap"] + k["plate_t"]
    ponta = y_face - k["adj_ball_in"] + k["ball_d"] / 2
    p = "LSU_MirrorMount_"
    return [
        (p + "Carrier_print", suporte(Cb, n, up, y_face, k), "print2"),
        (p + "Balls_6mm_top", compound([_esfera(k["ball_d"] / 2, _assento(s * k["ball_x"], y_face, k)) for s in (-1, 1)]), "steel"),
        (p + "Insert_M3x4_adj", _para_tras(_inserto(k), 0, y1, k["adj_z"]), "brass"),
        (p + "Adj_M3x12_DIN912", _para_tras(din912(3.0, 12.0), 0, ponta + 12.0, k["adj_z"]), "steel"),
        (p + "Nut_M3_DIN934", _para_tras(nut_din934(3.0), 0, y1, k["adj_z"]), "steel"),
    ]


def fixos(y_face, k=MM):
    """Peças presas à base: esfera de baixo, insertos e parafusos com mola."""
    y1 = y_face + k["gap"] + k["plate_t"]
    t = washer_din125(3.0).bounding_box().size.Z
    pos = [(s * k["pull_x"], k["pull_z"]) for s in (-1, 1)]
    ya = y1 + k["spring_l"]                            # mola -> arruela
    p = "LSU_MirrorMount_"
    return [
        (p + "Balls_6mm_low", _esfera(k["ball_d"] / 2, (0, y_face - k["adj_ball_in"], k["adj_z"])), "steel"),
        (p + "Insert_M3x4_pull", compound([_para_tras(_inserto(k), x, y_face, z) for x, z in pos]), "brass"),
        (p + "Scr_M3x20_DIN912", compound([_para_tras(din912(3.0, 20.0), x, ya + t, z) for x, z in pos]), "steel"),
        (p + "Washer_M3_DIN125", compound([_para_tras(washer_din125(3.0), x, ya, z) for x, z in pos]), "steel"),
        (p + "Spring_5x8", compound([_para_tras(spring(5.0, 0.5, k["spring_l"], 5.0), x, y1, z) for x, z in pos]), "steel"),
    ]


def girado(shape, graus, y_face, k=MM):
    """Gira em torno da linha das esferas do alto (o que o parafuso de ajuste faz)."""
    return rotated(shape, (1, 0, 0), graus, (0, y_face + k["ball_out"], k["ball_z"]))


def parts(d=None):
    import base_optica as bo
    import lsu_brother as lb
    Cb, n, up = bo.espelho_fundo_ref(dict(lb.BR, **(d or {})))
    return [(nm, bo._tilt(s), c) for nm, s, c in moveis(Cb, n, up, bo.Y_BACK) + fixos(bo.Y_BACK)]
