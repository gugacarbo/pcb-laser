"""Movimento linear: trilho MGN12, carro MGN12H, fuso T8, porca, acoplador, KP08.

Porta build123d de cad/parts/linear_motion.py."""
import functools
import math

from build123d import Edge, SkipClean, Solid, Vector, Wire
from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeEdge
from OCP.BRepLib import BRepLib
from OCP.Geom import Geom_CylindricalSurface
from OCP.Geom2d import Geom2d_Line, Geom2d_TrimmedCurve
from OCP.gp import gp_Ax3, gp_Dir, gp_Dir2d, gp_Pnt, gp_Pnt2d

from _comum import box, compound, cone, cyl, extrude, moved, poly_face, rotated

V = Vector


def _sem_limpar(fn):
    """O FreeCAD não funde faces depois de cada booleana: só onde há `.clean()` explícito."""
    @functools.wraps(fn)
    def wrapper(*args, **kwargs):
        antes, SkipClean.clean = SkipClean.clean, False
        try:
            return fn(*args, **kwargs)
        finally:
            SkipClean.clean = antes
    return wrapper


def _common(a, b):
    """`a.common(b)` do FreeCAD: só os sólidos da interseção."""
    r = a.intersect(b)
    solids = [s for x in (r or []) for s in x.solids()]
    return solids[0] if len(solids) == 1 else compound(solids)

MGN12 = dict(W=12.0, H=8.0, pitch=25.0, e=10.0, d=3.5, D=6.0, cb=4.5,
             carr_W=27.0, carr_L=45.4, carr_L1=32.4, carr_H=13.0, carr_H1=3.0,
             carr_B=20.0, carr_C=20.0)


@_sem_limpar
def mgn12_rail(length):
    """Trilho MGN12 ao longo de +Y, centrado em X, base em z=0, y∈[0,length]."""
    m = MGN12
    w, h = m["W"], m["H"]
    sec = [(-w / 2, 0), (w / 2, 0), (w / 2, 4.2), (w / 2 - 1.0, 5.2), (w / 2, 6.2),
           (w / 2, h), (-w / 2, h), (-w / 2, 6.2), (-w / 2 + 1.0, 5.2), (-w / 2, 4.2)]
    f = poly_face([(x, 0, z) for x, z in sec])
    rail = extrude(f, V(0, length, 0))
    n = int((length - 2 * m["e"]) // m["pitch"]) + 1
    off = (length - (n - 1) * m["pitch"]) / 2
    holes = []
    for i in range(n):
        y = off + i * m["pitch"]
        holes.append(cyl(m["d"] / 2, h, V(0, y, 0)))
        holes.append(cyl(m["D"] / 2, m["cb"], V(0, y, h - m["cb"])))
    return rail.cut(*holes)


@_sem_limpar
def mgn12h_carriage():
    """Carro MGN12H centrado na origem em X/Y; z=0 é a base do trilho.

    Retorna (corpo_metálico, tampas_e_vedações)."""
    m = MGN12
    W, L1, L, H, H1 = m["carr_W"], m["carr_L1"], m["carr_L"], m["carr_H"], m["carr_H1"]
    chan_w, chan_h = m["W"] + 0.8, m["H"] + 0.6 - H1
    body = box(W, L1, H - H1, V(-W / 2, -L1 / 2, H1))
    body = body.cut(box(chan_w, L1, chan_h, V(-chan_w / 2, -L1 / 2, H1)))
    for sx in (-1, 1):
        for sy in (-1, 1):
            body = body.cut(cyl(1.25, 3.5, V(sx * m["carr_B"] / 2, sy * m["carr_C"] / 2, H - 3.5)))
    cap_l = (L - L1) / 2
    caps = []
    for sy in (-1, 1):
        y0 = L1 / 2 if sy > 0 else -L1 / 2 - cap_l
        c = box(W - 1.0, cap_l, H - H1 - 1.0, V(-(W - 1.0) / 2, y0, H1 + 0.5))
        c = c.cut(box(chan_w, cap_l, chan_h, V(-chan_w / 2, y0, H1)))
        caps.append(c)
    nipple = cyl(1.5, 3.0, V(0, L / 2, H - 2.5), V(0, 1, 0))
    return body, compound(caps + [nipple])


# ---------------------------------------------------------------- varão + LM8UU + SK8
LM8UU = dict(d=8.0, D=15.0, L=24.0, groove_w=1.1, groove_pitch=17.5, groove_d=14.3)
SK8 = dict(d=8.0, h=20.0, W=42.0, H=32.8, T=14.0, base_t=6.0, tower_w=22.0, bolt=32.0, bolt_d=5.5)


@_sem_limpar
def smooth_rod(length, d=8.0):
    """Varão retificado ao longo de +Y, eixo em x=z=0, y∈[0,length]."""
    return cyl(d / 2, length, V(0, 0, 0), V(0, 1, 0))


@_sem_limpar
def lm8uu():
    """Rolamento linear LM8UU (Ø8×Ø15×24) ao longo de Y, centrado na origem."""
    m = LM8UU
    L = m["L"]
    b = cyl(m["D"] / 2, L, V(0, -L / 2, 0), V(0, 1, 0))
    for sgn in (-1, 1):   # canais dos anéis de retenção
        y = sgn * m["groove_pitch"] / 2 - m["groove_w"] / 2
        g = cyl(m["D"] / 2, m["groove_w"], V(0, y, 0), V(0, 1, 0)).cut(
            cyl(m["groove_d"] / 2, m["groove_w"], V(0, y, 0), V(0, 1, 0)))
        b = b.cut(g)
    return b.cut(cyl(m["d"] / 2, L, V(0, -L / 2, 0), V(0, 1, 0)))


@_sem_limpar
def sk8():
    """Suporte de varão SK8. Base em z=0, centrado em X/Y, furo do varão ao
    longo de Y na altura h=20. Base 42×14×6, furos M5 a 32 mm."""
    s = SK8
    T, W = s["T"], s["W"]
    base = box(W, T, s["base_t"], V(-W / 2, -T / 2, 0))
    tw = s["tower_w"]
    tower = box(tw, T, s["H"] - tw / 2, V(-tw / 2, -T / 2, 0))
    cap = cyl(tw / 2, T, V(0, -T / 2, s["H"] - tw / 2), V(0, 1, 0))
    body = base.fuse(tower).fuse(cap).clean()
    body = body.cut(cyl(s["d"] / 2, T, V(0, -T / 2, s["h"]), V(0, 1, 0)))
    body = body.cut(box(1.0, T, s["H"] - s["h"], V(-0.5, -T / 2, s["h"])))   # fenda de aperto
    body = body.cut(cyl(1.75, tw, V(-tw / 2, 0, s["h"] + 7), V(1, 0, 0)))  # parafuso de aperto M3
    for sx in (-1, 1):
        body = body.cut(cyl(s["bolt_d"] / 2, s["base_t"], V(sx * s["bolt"] / 2, 0, 0)))
    return body


@_sem_limpar
def lm8uu_block_print(height_below, height_above, length=30.0, width=26.0, holes_y=(0.0,), insert=None):
    """Bloco impresso que segura um LM8UU (eixo ao longo de Y, centro na origem).
    Vai de z=-height_below até z=height_above (topo encosta na mesa).
    insert=(raio, profundidade): furos de inserto roscado no topo em vez do furo passante M3."""
    blk = box(width, length, height_below + height_above,
                       V(-width / 2, -length / 2, -height_below))
    blk = blk.cut(cyl(LM8UU["D"] / 2, length, V(0, -length / 2, 0), V(0, 1, 0)))
    # rasgo inferior para o varão passar com folga
    blk = blk.cut(box(LM8UU["d"] + 3, length, height_below, V(-(LM8UU["d"] + 3) / 2, -length / 2, -height_below)))
    for hy in holes_y:   # furos M3 para fixar na mesa (um par por posição)
        for sx in (-1, 1):
            if insert:
                r, dpt = insert
                blk = blk.cut(cyl(r, dpt, V(sx * 9.5, hy, height_above - dpt)))
            else:
                blk = blk.cut(cyl(1.6, height_above, V(sx * 9.5, hy, 0)))
    return blk



@_sem_limpar
def _teardrop(axis, r, length, c, sign=1, up=1):
    """Furo cego em gota para furos horizontais sem suporte.

    `axis` = "x" ou "z": direção do furo; `c` = centro da boca; o furo avança `sign` * `length`.
    `up` = +1 ou -1: sentido de Y que fica para cima na impressão. A ponta da gota aponta
    para lá, a 45° (o teto do furo não passa de 45° e não precisa de suporte)."""
    d = V(sign, 0, 0) if axis == "x" else V(0, 0, sign)
    furo = cyl(r, length, c, d)
    k = r / math.sqrt(2.0)
    if axis == "z":
        pts = [(c.X - k, c.Y + up * k, c.Z), (c.X + k, c.Y + up * k, c.Z), (c.X, c.Y + up * r * math.sqrt(2.0), c.Z)]
    else:
        pts = [(c.X, c.Y + up * k, c.Z - k), (c.X, c.Y + up * k, c.Z + k), (c.X, c.Y + up * r * math.sqrt(2.0), c.Z)]
    tri = extrude(poly_face(pts), d * length)
    return furo.fuse(tri)


@_sem_limpar
def _bed_chamfer(shp, y_bed, c=0.6):
    """Chanfro de c mm nas arestas externas da face que vai na mesa (evita a 'pata de elefante')."""
    edges = [e for e in shp.edges() if abs(e.bounding_box().min.Y - y_bed) < 1e-6 and abs(e.bounding_box().max.Y - y_bed) < 1e-6]
    try:
        return shp.chamfer(c, None, edges)
    except Exception as exc:      # chanfro é só acabamento: sem ele a peça continua válida
        print(f"  aviso: chanfro da face de impressão não aplicado ({exc})")
        return shp


@_sem_limpar
def lm8uu_pillow_print(height_above, length=49.0, width=28.0, flange_w=28.0,
                       flange_t=3.0, holes=((-9.5, -18.0), (9.5, -18.0), (-9.5, 18.0), (9.5, 18.0)),
                       insert=(2.0, 6.0), bore_d=15.1, lip=1.5, lip_r=6.5, ext_back=0.0,
                       keel=19.0, slit=1.0, ear_t=7.0, clamp_y=(-16.0, 0.0, 16.0), head_side=1,
                       screw_d=3.4, head_d=7.6, head_h=3.0, wall=4.0,
                       pad_back_drop=2.0):
    """Mancal impresso de um LM8LUU (eixo em Y, centro na origem), de z=-keel a height_above
    (aba de apoio sob a mesa em z = height_above).

    **Impressão em pé**, com a ponta da frente (-Y, com o batente `lip`) na mesa: o furo do
    rolamento fica vertical (redondo, sem suporte), o batente imprime plano direto na mesa (sem
    ponte) e o perfil inteiro é uma extrusão em Y, então não tem balanço. Sem filetes nem
    chanfro na face da mesa: só os chanfros de 45° (gussets) sob a aba e um chanfro de 0,6 mm
    na boca aberta do furo (+Y, guia de entrada do rolamento).

    **Perfil:** um anel de parede constante `wall` em volta do rolamento (flexiona por igual
    quando a fenda fecha, sem ovalizar o furo), a aba plana em cima (da largura do bloco: os
    insertos ficam dentro dela), a quilha com as duas orelhas do aperto em baixo e, só nas
    duas pontas, uma sapata sob a aba em volta de cada par de insertos (2,5 mm de plástico
    abaixo deles). No meio o anel encosta direto na aba.

    **Aperto:** uma fenda de `slit` mm em baixo, ao longo de todo o bloco, deixa o furo abrir
    para o LM8LUU entrar; 3 parafusos M3 (em y = `clamp_y`) atravessam as duas orelhas da
    quilha e fecham a fenda. A cabeça do M3 fica num rebaixo da orelha do lado `head_side`
    (+1 = +X); do outro lado o parafuso rosqueia num inserto M3 (`insert`). O LM8LUU entra
    por +Y até o ressalto `lip` da ponta -Y. `ext_back` alonga o bloco só para +Y (ex.: para
    acionar um fim de curso). Os furos dos insertos da mesa e do aperto são horizontais na
    impressão e têm forma de gota (ponta para +Y, o topo da impressão)."""
    L2, ha = length / 2, height_above
    length = length + ext_back
    hw, ft, g = width / 2, flange_t, 5.0
    kh = slit / 2 + ear_t                                    # meia largura da quilha
    fw = flange_w / 2
    R = bore_d / 2 + wall                                    # raio de fora do anel
    r, dpt = insert
    z_pad = ha - dpt - 2.5                                   # fundo da sapata dos insertos
    y0 = V(0, length, 0)
    yb = -L2 + length                                        # ponta +Y (aberta, topo da impressão)
    zf = ha - ft
    e = 1.0                                                  # chanfro de 45° das arestas longas
    aba = [(-fw, zf), (fw, zf), (fw, ha - e), (fw - e, ha), (-(fw - e), ha), (-fw, ha - e)]
    # quilha sem chanfro embaixo: o rebaixo da cabeça e a porca ficam a ~1,4 mm do fundo e o
    # chanfro afinaria essa parede até virar fio
    quilha = [(-kh, 0.0), (kh, 0.0), (kh, -keel), (-kh, -keel)]
    parts = [cyl(R, length, V(0, -L2, 0), V(0, 1, 0)),               # anel
             extrude(poly_face([(x, -L2, z) for x, z in aba]), y0),
             extrude(poly_face([(x, -L2, z) for x, z in quilha]), y0)]
    # alma de 45° do anel até a aba, no bloco todo: sem ela o anel só encosta na aba por um
    # pescoço estreito e a rigidez lateral cai ~1/3
    t = ((hw + zf) - math.sqrt((hw + zf) ** 2 - 2 * (hw * hw + zf * zf - R * R))) / 2 + 0.5
    web = [(-hw, zf), (hw, zf), (hw - t, zf - t), (-(hw - t), zf - t)]
    parts.append(extrude(poly_face([(x, -L2, z) for x, z in web]), y0))
    # sapata dos insertos só nas pontas, em volta de cada fila de furos: termina para dentro
    # numa rampa de 45° (simétrica nas duas pontas; a da ponta +Y, topo da impressão, imprime
    # sem suporte por causa dela) e os cantos de baixo têm chanfro de 45° até o anel.
    c = 3.0
    for side in (-1, 1):
        ys = [hy for _, hy in holes if hy * side > 0]
        if not ys:
            continue
        zp = z_pad if side < 0 else z_pad - pad_back_drop   # a de trás desce mais: o rolete da micro chave bate nela
        hp = zf - zp
        if side < 0:
            y1 = max(ys) + r + 2.5
            yz = [(-L2, zp), (y1, zp), (y1 + hp, zf), (-L2, zf)]
        else:
            y1 = min(ys) - r - 2.5
            yz = [(y1, zp), (yb, zp), (yb, zf), (y1 - hp, zf)]
        side_p = extrude(poly_face([(-hw, y, z) for y, z in yz]), V(width, 0, 0))
        xz = [(-hw, zf), (hw, zf), (hw, zp + c), (hw - c, zp), (-(hw - c), zp), (-hw, zp + c)]
        parts.append(_common(side_p, extrude(poly_face([(x, -L2, z) for x, z in xz]), y0)))
    if fw > hw + 0.1:
        for sgn in (-1, 1):                                  # chanfros de 45° sob a aba
            tri = [(sgn * hw, zf - g), (sgn * hw, zf), (sgn * (hw + g), zf)]
            parts.append(extrude(poly_face([(x, -L2, z) for x, z in tri]), y0))
    blk = parts[0].fuse(*parts[1:]).clean()
    blk = blk.cut(cyl(bore_d / 2, length - lip, V(0, -L2 + lip, 0), V(0, 1, 0)))
    blk = blk.cut(cone(bore_d / 2 + 0.6, bore_d / 2, 0.6, V(0, yb, 0), V(0, -1, 0)))      # entrada (+Y)
    blk = blk.cut(cyl(lip_r, lip, V(0, -L2, 0), V(0, 1, 0)))
    blk = blk.cut(box(slit, length, keel, V(-slit / 2, -L2, -keel)))     # fenda do aperto
    # insertos da mesa (topo): furo em gota (ponta para +Y, topo da impressão)
    for hx, hy in holes:
        blk = blk.cut(_teardrop("z", r, dpt, V(hx, hy, ha - dpt), up=1))
    # aperto: 3 M3 atravessando a quilha. Cabeça (com arruela) num rebaixo da orelha do lado
    # `head_side`; do outro lado a porca M3 fica presa num alojamento sextavado
    zs, hs, cbd, (ns, nd) = _clamp_geom(keel, bore_d, ear_t, head_h, head_side, slit, wall)
    xh, xn = hs * kh, -hs * kh                              # faces de fora (cabeça / porca)
    rc = ns / math.sqrt(3)
    for yy in clamp_y:
        blk = blk.cut(_teardrop("x", screw_d / 2, 2 * kh, V(xh, yy, zs), sign=-hs, up=1))
        blk = blk.cut(_teardrop("x", head_d / 2, cbd, V(xh, yy, zs), sign=-hs, up=1))
        # alojamento da porca: vértice para +Y (topo da impressão), o teto fica a 60° e imprime
        hexf = poly_face([(xn, yy + rc * math.cos(math.radians(60 * k)), zs + rc * math.sin(math.radians(60 * k)))
                          for k in range(6)])
        blk = blk.cut(extrude(hexf, V(hs * nd, 0, 0)))
    return blk


def _clamp_geom(keel, bore_d, ear_t, head_h, head_side, slit=2.0, wall=4.0):
    """z dos M3 do aperto, lado da cabeça, profundidade do rebaixo da cabeça e (sextavado com
    folga, profundidade) do alojamento da porca."""
    # no meio da orelha, na face de fora: entre o fundo da quilha e o ponto onde a orelha encontra
    # o anel (o rebaixo Ø7,6 da cabeça precisa de ~1,2 mm de parede dos dois lados)
    kh, R = slit / 2 + ear_t, bore_d / 2 + wall
    zs = (-math.sqrt(R * R - kh * kh) - keel) / 2
    return zs, head_side, ear_t - head_h - 0.4, (5.5 + 0.3, 2.4 + 0.9)   # porca 0,9 mm para dentro: M3x12 não sai da orelha


@_sem_limpar
def lm8uu_clamp_hardware(keel=17.0, slit=1.0, ear_t=7.0, bore_d=15.1, head_h=3.0, head_side=1,
                         clamp_y=(-16.0, 0.0, 16.0), screw_len=12.0):
    """Parafusos M3 DIN 912, arruelas DIN 125 e porcas DIN 934 do aperto do bloco, no frame do
    bloco (eixo do rolamento em Y, centro na origem). Retorna (parafusos, arruelas, porcas)."""
    import fasteners                  # porta build123d de cad/parts/fasteners.py
    zs, hs, cbd, (_, nd) = _clamp_geom(keel, bore_d, ear_t, head_h, head_side, slit)
    kh = slit / 2 + ear_t
    t = fasteners.DIN125[3.0]["t"]
    rot = 90 * hs                                           # +Z local -> +hs·X
    xf = hs * (kh - cbd)                                    # fundo do rebaixo da cabeça
    xn = -hs * (kh - nd)                                    # fundo do alojamento da porca
    scr, wsh, nut = [], [], []
    for yy in clamp_y:
        w = rotated(fasteners.washer_din125(3.0), V(0, 1, 0), rot)
        w = moved(w, xf, yy, zs)
        sc = rotated(fasteners.din912(3.0, screw_len), V(0, 1, 0), rot)
        sc = moved(sc, xf + hs * t, yy, zs)
        n = rotated(fasteners.nut_din934(3.0), V(0, 0, 1), 90)   # vértice para Y, como o alojamento
        n = rotated(n, V(0, 1, 0), -rot)                         # +Z local -> -hs·X
        n = moved(n, xn, yy, zs)
        scr.append(sc); wsh.append(w); nut.append(n)
    return scr, wsh, nut


@_sem_limpar
def t8_nut_bracket_print(height_top, depth=16.0, boss_r=14.0, web_top_hw=16.0, flange_w=None,
                         flange_ext=0.0, flange_t=4.0, holes=((-11.0, 4.5), (11.0, 4.5), (-11.0, 11.5), (11.0, 11.5)),
                         insert=(2.0, 6.0), nut_bore=5.2, nut_pilot=(1.4, 10.0, 8.0),
                         nut_recess=(11.3, 3.5), top_ext=8.0, top_ext_h=8.5, top_ext_g=1.0,
                         window=(6.5, 1.7, 3.0)):
    """Suporte da porca de flange T8: eixo do fuso em Y passando pela origem, corpo de y=0 a
    `depth`, topo (mesa) em z=height_top. O flange da porca (Ø22 × 3,5) entra num rebaixo
    `nut_recess` (raio, profundidade) na face y=0 e fica faceando; o flange encosta no fundo
    do rebaixo, em y = profundidade.

    **Impressão em pé**, com a face de trás (y = `depth`) na mesa: o rebaixo fica aberto para
    cima (sem ponte), o fundo dele, onde a porca encosta, é uma face de topo plana, e o furo
    da porca e os furos-piloto dos M3 ficam verticais. Sem filetes: o perfil é
    uma extrusão em Y (ressalto redondo e alma que alarga até o topo, com a lateral contínua;
    `flange_w` volta a ter uma aba saliente) com chanfro de 1 mm nas arestas longas do topo e
    um de 0,6 mm na face da mesa. 4 insertos M3 no topo, em gota (ponta para -Y, o topo da
    impressão)."""
    ht, ft = height_top, flange_t
    boss = cyl(boss_r, depth, V(0, 0, 0), V(0, 1, 0))
    e = 1.0                                              # chanfro de 45° nas arestas longas do topo
    if flange_w is None:
        # sem aba saliente: a alma sobe com a mesma inclinação até o topo (lateral contínua)
        wt = web_top_hw + (web_top_hw - boss_r) * ft / (ht - ft)
        pts = [(-boss_r, 0.0), (boss_r, 0.0), (wt, ht - e), (wt - e, ht), (-(wt - e), ht), (-wt, ht - e)]
        web = extrude(poly_face([(x, 0.0, z) for x, z in pts]), V(0, depth, 0))
        extra = []
    else:
        pts = [(-boss_r, 0.0, 0.0), (boss_r, 0.0, 0.0), (web_top_hw, 0.0, ht - ft), (-web_top_hw, 0.0, ht - ft)]
        web = extrude(poly_face(pts), V(0, depth, 0))
        fw = flange_w / 2
        aba = [(-fw, ht - ft), (fw, ht - ft), (fw, ht - e), (fw - e, ht), (-(fw - e), ht), (-fw, ht - e)]
        extra = [extrude(poly_face([(x, 0.0, z) for x, z in aba]), V(0, depth + flange_ext, 0))]
        if fw > web_top_hw + 0.1:                        # aba mais larga que a alma: chanfros de 45° embaixo
            for sgn in (-1, 1):
                tri = [(sgn * (web_top_hw - 1.0), 0.0, ht - ft - 5.0), (sgn * (web_top_hw - 1.0), 0.0, ht - ft),
                       (sgn * min(fw, web_top_hw + 5.0), 0.0, ht - ft)]
                extra.append(extrude(poly_face(tri), V(0, depth + flange_ext, 0)))
    if top_ext > 0:
        # topo alongado para -Y (por cima do flange da porca): afasta as fileiras de insertos e
        # reduz a alavanca do empuxo do fuso. Embaixo, rampa de 45° de `top_ext_g` (curta, para
        # não tapar as cabeças dos M3 do flange e ficar acima da janela: se o piso da janela
        # cruza a rampa, sobra uma cunha de parede zero). Imprime sem suporte: cresce para o topo (-Y).
        zb = ht - top_ext_h
        yz = [(-top_ext, ht), (0.0, ht), (0.0, zb - top_ext_g), (-top_ext_g, zb), (-top_ext, zb)]
        xr = 40.0
        ext = extrude(poly_face([(-xr, y, z) for y, z in yz]), V(2 * xr, 0, 0))
        xz = pts if flange_w is None else aba            # mesma silhueta XZ do topo do suporte
        wp = extrude(poly_face([(x, -top_ext, z) for x, z in xz]), V(0, top_ext + depth, 0))
        extra.append(_common(ext, wp))
    br = boss.fuse(*([web] + extra)).clean()
    br = _bed_chamfer(br, depth + flange_ext if flange_w is not None else depth)
    br = br.cut(cyl(nut_bore, depth, V(0, 0, 0), V(0, 1, 0)))
    rr, rd = nut_recess
    if rd > 0:                                           # rebaixo do flange da porca
        br = br.cut(cyl(rr, rd, V(0, 0, 0), V(0, 1, 0)))
    if window:
        # janela vazada ao longo de Y entre o rebaixo da porca e o topo, no meio (os insertos
        # ficam em x = ±11): (meia largura, parede até o rebaixo, espessura do topo). Na
        # impressão ela é vertical, então sai sem suporte; cantos a 45°.
        wh, wb, wt_ = window
        z0, z1, k = rr + wb, ht - wt_, 2.0
        if z1 - z0 > 2 * k:
            wpts = [(-wh + k, z0), (wh - k, z0), (wh, z0 + k), (wh, z1 - k), (wh - k, z1),
                    (-wh + k, z1), (-wh, z1 - k), (-wh, z0 + k)]
            y_lo = -top_ext if top_ext > 0 else 0.0
            br = br.cut(extrude(poly_face([(x, y_lo, z) for x, z in wpts]), V(0, depth - y_lo, 0)))
    pr, pd, pc = nut_pilot
    for k in range(4):                                   # M3 do flange da porca: rosca no plástico
        a = math.radians(45 + 90 * k)
        br = br.cut(cyl(pr, pd, V(pc * math.cos(a), rd, pc * math.sin(a)), V(0, 1, 0)))
    r, dpt = insert
    for hx, hy in holes:
        br = br.cut(_teardrop("z", r, dpt, V(hx, hy, ht - dpt), up=-1))
    return br

TR8 = dict(d=8.0, pitch=2.0)   # perfil Tr (ISO 2904): flanco 30°


def _tr_dims(d, pitch):
    """Dimensões do perfil trapezoidal ISO 2904 (folga ac = 0,25 para P ≤ 5)."""
    ac = 0.25
    h3 = 0.5 * pitch + ac               # profundidade do filete
    d3 = d - 2 * h3                     # diâmetro do núcleo
    crest = 0.366 * pitch               # largura da crista
    root = crest + 2 * h3 * math.tan(math.radians(15))
    return d3, crest, root


def _helix(pitch, height, radius):
    """`Part.makeHelix`: reta 2D enrolada no cilindro, com a curva 3D na precisão padrão do OCCT
    (1e-5). O `make_helix` do build123d usa 1e-9, e a curva diferente muda a superfície do filete."""
    surf = Geom_CylindricalSurface(gp_Ax3(gp_Pnt(0, 0, 0), gp_Dir(0, 0, 1)), radius)
    u, v = 2 * math.pi, pitch
    n = math.hypot(u, v)
    seg = Geom2d_TrimmedCurve(Geom2d_Line(gp_Pnt2d(0, 0), gp_Dir2d(u / n, v / n)), 0, height / (v / n))
    edge = BRepBuilderAPI_MakeEdge(seg, surf).Edge()
    BRepLib.BuildCurves3d_s(edge, 1e-5, MaxSegment=0)
    return Wire([Edge(edge)])


_THREAD_CACHE = {}


@_sem_limpar
def _thread_turn(d, pitch, lead, starts):
    """Um passo de hélice (altura = lead) com todos os filetes, eixo +Z, z∈[~0,lead]."""
    key = (d, pitch, lead, starts)
    if key in _THREAD_CACHE:
        return _THREAD_CACHE[key]
    d3, crest, root = _tr_dims(d, pitch)
    r_in = d3 / 2 - 0.15                # entra um pouco no núcleo (fusão visual)
    r_out = d / 2
    prof = Wire.make_polygon([V(r_in, 0, -root / 2), V(r_out, 0, -crest / 2),
                              V(r_out, 0, crest / 2), V(r_in, 0, root / 2)], close=True)
    helix = _helix(lead, lead, r_in)
    turn = Solid.sweep(prof, helix, make_solid=True, is_frenet=True)
    solids = []
    for k in range(starts):
        s = rotated(turn, V(0, 0, 1), 360.0 * k / starts)
        s = moved(s, 0, 0, pitch * k)        # entradas defasadas de um passo
        solids.append(s)
    _THREAD_CACHE[key] = solids
    return solids


@_sem_limpar
def t8_screw(length, pitch=2.0, starts=1, threaded=True):
    """Fuso trapezoidal Tr8 ao longo de +Y, eixo em x=z=0, y∈[0,length].

    pitch: passo entre filetes; starts: nº de entradas (avanço = pitch·starts).
    Tr8×2 → pitch=2, starts=1 · Tr8×8 (impressora 3D) → pitch=2, starts=4.
    Retorna (núcleo, filetes) — filetes é um compound de voltas de hélice.
    """
    d = TR8["d"]
    if not threaded:
        return cyl(d / 2, length, V(0, 0, 0), V(0, 1, 0)), compound([])
    d3, _, root = _tr_dims(d, pitch)
    lead = pitch * starts
    core = cyl(d3 / 2, length)
    base = _thread_turn(d, pitch, lead, starts)
    clip = cyl(d / 2 + 0.1, length)
    turns = []
    z = -lead
    while z < length:
        for s in base:
            c = moved(s, 0, 0, z)
            bb = c.bounding_box()
            if bb.max.Z <= 0 or bb.min.Z >= length:
                continue
            if bb.min.Z < 0 or bb.max.Z > length:
                c = _common(c, clip)
            turns.append(c)
        z += lead
    threads = compound(turns)
    core, threads = (rotated(s, V(1, 0, 0), -90) for s in (core, threads))   # Z -> Y
    return core, threads


@_sem_limpar
def t8_flange_nut():
    """Porca de flange T8 (latão): flange Ø22×3,5 em y∈[-3,5,0], corpo Ø10,2 até y=11,5."""
    fl = cyl(11.0, 3.5, V(0, -3.5, 0), V(0, 1, 0))
    for k in range(4):
        ang = math.radians(45 + 90 * k)
        fl = fl.cut(cyl(1.75, 3.5, V(8 * math.cos(ang), -3.5, 8 * math.sin(ang)), V(0, 1, 0)))
    body = cyl(5.1, 11.5, V(0, 0, 0), V(0, 1, 0))
    nut = fl.fuse(body)
    return nut.cut(cyl(4.0, 15.0, V(0, -3.5, 0), V(0, 1, 0)))


@_sem_limpar
def coupler_5x8(length=25.0, d=19.0):
    """Acoplador 5→8 ao longo de +Y, y∈[0,length]."""
    c = cyl(d / 2, length, V(0, 0, 0), V(0, 1, 0))
    for y in (length * 0.35, length * 0.55):
        groove = cyl(d / 2, 1.2, V(0, y, 0), V(0, 1, 0)).cut(
            cyl(d / 2 - 2.0, 1.2, V(0, y, 0), V(0, 1, 0)))
        c = c.cut(groove)
    return c


@_sem_limpar
def kp08():
    """Mancal KP08 (furo 8, altura de centro 15). Eixo ao longo de Y, centro do
    furo em (0,0,0); base em z=-15. Comprimento 55 em X, espessura 13 em Y.

    Retorna (carcaça, rolamento)."""
    base = box(55, 13, 6, V(-27.5, -6.5, -15))
    hub = cyl(14, 13, V(0, -6.5, 0), V(0, 1, 0))
    hub = _common(hub, box(30, 13, 30, V(-15, -6.5, -15)))
    web = box(30, 13, 15, V(-15, -6.5, -15))
    housing = base.fuse(hub).fuse(web).clean()
    for sx in (-1, 1):
        housing = housing.cut(cyl(2.5, 6, V(sx * 21, 0, -15)))
    housing = housing.cut(cyl(11, 13, V(0, -6.5, 0), V(0, 1, 0)))
    brg = cyl(11, 13, V(0, -6.5, 0), V(0, 1, 0)).cut(
        cyl(4, 13, V(0, -6.5, 0), V(0, 1, 0)))
    return housing, brg
