"""Medidor de foco: dois ponteiros vermelhos (650 nm) que convergem no plano focal.

Sob a chapa do berço só sobram ~10 mm até a placa (a LSU foca a ~18 mm da janela). O fundo da
carcaça sobe para trás, e a partir de y ≈ 157 sobram mais de 13 mm entre a chapa e ele. O medidor
fica ali, sob a LSU: a parte de cima do bloco ocupa uma janela da chapa; a de baixo, mais larga,
encosta por baixo da chapa e segue para trás numa lingueta, presa por 2 M3 x 6 rosqueados na
chapa. A mesa é plana e corre nos varões, então a altura do topo da placa ali vale para a linha
de varredura. Só mede com a placa sob o ponto (y = 167).

Dois módulos laser Ø6 (ponto, 5 mW) a ±45° no plano XZ miram o mesmo ponto, no topo da placa
quando ela está no foco:
    - placa no foco: um ponto só;
    - fora do foco: dois pontos separados em X por 2·Δz·tan 45° = 2·Δz (0,1 mm -> 0,2 mm).
Não precisa de referência (nem de acender o 405), e 650 nm não sensibiliza o dry film.

Leitura pela frente da máquina, rente à mesa, pelo vão entre a chapa e a placa: a separação em X
fica de frente para quem olha; um desvio em Y (lente torta do módulo) quase não aparece.

Mira (só um grau de liberdade, a altura do cruzamento):
    - o módulo da esquerda é a referência, colado num furo do bloco;
    - o da direita é colado num balancim que gira num pino M3 (eixo Y), acima do módulo. O braço
      do balancim desce até o vão entre a chapa e a placa, onde um M3 x 12 horizontal (inserto
      no bloco) empurra para -X. Uma mola Ø5 em pé sobre a luva, num bolso que sobe no bloco,
      empurra a luva para baixo e mantém o braço contra o parafuso. Por esse vão, pelo lado direito
      da máquina, uma chave Allen 2,5 longa alcança a cabeça com a placa no lugar: dá para
      ajustar olhando os pontos.
Os parafusos de mira do esboço anterior (a 90°, pela frente e pelo chanfro de baixo) não tinham
acesso com a máquina montada: batiam na chapa, na LSU ou na mesa.

Fiação: os fios saem por trás de cada módulo, sobem para trás do balancim e descem por um canal
até a lingueta, de onde o cabo de 2 vias segue para trás, sob a chapa.

Referencial local: x absoluto da máquina, y = 0 na borda de trás da janela da chapa (y < 0 para
frente), z = 0 no fundo da chapa (z negativo para baixo). `ht` = fundo da chapa -> plano focal,
calculado no gen_mvp.

Porta build123d de cad/parts/focus_pointer.py.
"""
import functools
import math

from build123d import Axis, Location, Plane, Shape, SkipClean, Solid
from OCP.BRep import BRep_Tool
from OCP.BRepAdaptor import BRepAdaptor_Curve
from OCP.GCPnts import GCPnts_UniformAbscissa
from OCP.gp import gp_Pnt, gp_Trsf
from OCP.ShapeUpgrade import ShapeUpgrade_UnifySameDomain

from _comum import V, box, compound, cyl, extrude, poly_face, rotated
from ld405 import _rotacao, din912, insert_m3, route, spring

Y = V(0, 1, 0)

FP = dict(
    x_c=0.0,                    # x do ponto de convergência
    y_t=-14.0,                  # y do ponto de convergência (e do plano dos módulos)
    ht=9.9,                     # fundo da chapa -> plano focal (sobrescrito pelo gen_mvp)
    ang=45.0,                   # inclinação de cada módulo em relação à vertical
    mod_d=6.0, mod_l=10.5,      # módulo laser 650 nm Ø6 x 10,5 (ponto, 3–5 V)
    bore_d=6.1,                 # furo do módulo (justo + cola epóxi)
    d_exit=15.0,                # ponto de convergência -> boca do módulo (ao longo do feixe)
    beam_hole=2.0,              # raio do furo de saída do feixe
    # bloco: parte de cima (na janela da chapa) e de baixo (sob a chapa, mais larga)
    top=(-31.5, 31.5, 14.8),    # x0, x1, z1 na face da frente (fundo da carcaça: folga ≥ 1,5)
    top_slope=0.35,             # o topo sobe para trás junto com o fundo da carcaça (~0,357)
    low=(-30.0, 36.0, -7.2),    # x0, x1, z0
    y_blk=(-24.0, -1.0),        # y0 (face da frente), y1 (face de trás)
    tongue=(-20.0, 20.0, 14.0, 6.0),              # lingueta sob a chapa: x0, x1, y1, espessura
    screws=((-12.0, 8.0), (12.0, 8.0)),           # M3 x 6 de baixo, rosca M3 na chapa
    screw_cb=(6.4, 3.2),
    win_clr=0.5,                # folga da janela da chapa em volta do bloco
    # balancim do módulo da direita
    rk_t=10.0,                  # espessura em Y
    rk_wall=1.6,                # parede em volta do módulo
    pivot=(25.0, 6.5), pivot_r=3.8, pin_d=3.2, pin_l=18.0,
    arm=(22.5, 26.5, -6.3),     # braço: x0, x1, z0 (de baixo)
    rk_clr=0.6, rk_yclr=0.3,    # folga do bolso do balancim (XZ, Y)
    rk_range=5.0,               # giro livre do balancim (±°): ±1,8 mm na altura do cruzamento
    # ajuste: M3 horizontal (inserto no bloco) contra o braço; a mola, em pé sobre a luva, empurra
    # a luva para baixo (torque contrário)
    adj_z=-3.2, adj_l=12.0, pitch=0.5,
    spring_x=11.0, spring_d=5.0, pad_w=5.8, spring_wall=1.4,
    # rebaixo em V sob os feixes: faces perpendiculares aos feixes a `notch_t` do alvo
    notch_t=9.0, notch_y1=-8.0,
    # fiação
    wire_y=-5.0, wire_z=-3.0, wire_r=1.6, cable_d=3.5, cable_show=25.0,
    bay_r=2.8, bay_l=2.5,       # vão atrás do módulo, onde os fios dobram para trás
)


def _sem_limpar(f):
    """Booleanas sem o `clean()` automático do build123d, como no FreeCAD: só limpa onde o
    original chama `removeSplitter` (limpar a cada corte deixa o bloco inválido)."""
    @functools.wraps(f)
    def g(*args, **kwargs):
        antes, SkipClean.clean = SkipClean.clean, False
        try:
            return f(*args, **kwargs)
        finally:
            SkipClean.clean = antes
    return g


def _remove_splitter(shape):
    """`removeSplitter()` do FreeCAD: funde as faces coplanares/cossuperficiais, mas não as
    arestas. O `clean()` do build123d funde também as arestas: muda a amostragem do bolso do
    balancim e deixa o bloco inválido."""
    u = ShapeUpgrade_UnifySameDomain(shape.wrapped, False, True, False)
    u.Build()
    return compound(Shape.cast(u.Shape()).solids())


def _box(x0, x1, y0, y1, z0, z1):
    return box(x1 - x0, y1 - y0, z1 - z0, (x0, y0, z0))


def _cyl(r, p0, p1):
    v = p1 - p0
    return cyl(r, v.length, p0, v)


def _orient(shape, origin, zdir):
    """Leva o +Z local de `shape` para `zdir`, com a origem em `origin` (forma nova, sem Placement)."""
    mover = gp_Trsf()
    mover.SetTranslation(gp_Pnt(0, 0, 0), gp_Pnt(*tuple(V(origin))))
    return shape.moved(Location(mover.Multiplied(_rotacao((0, 0, 1), zdir))))


def _prism_xz(pts, y0, y1):
    """Prisma de seção poligonal no plano XZ, de y0 a y1."""
    return extrude(poly_face([V(x, y0, z) for x, z in pts]), V(0, y1 - y0, 0))


def frame(d, s):
    """Para o módulo do lado s (±1): alvo e u (do módulo para o alvo, no plano XZ)."""
    a = math.radians(d["ang"])
    tgt = V(d["x_c"], d["y_t"], -d["ht"])
    u = V(-s * math.sin(a), 0, -math.cos(a))            # desce e vai para o centro
    return tgt, u


def axis_pt(d, s, t):
    """Ponto no eixo do módulo do lado s, a distância t do alvo."""
    tgt, u = frame(d, s)
    return tgt - u * t


def pivot_pt(d):
    return V(d["pivot"][0], d["y_t"], d["pivot"][1])


def laser_module(d):
    """Módulo 650 nm Ø6 (tubo de latão): boca em z = 0, traseira em z = mod_l. Devolve (corpo,
    lente). A lente fica recuada na boca; a traseira tem o rebaixo do epóxi, de onde saem os fios."""
    r, L = d["mod_d"] / 2, d["mod_l"]
    body = cyl(r, L)
    body = body.cut(cyl(2.2, 0.8))                             # célula da lente
    body = body.cut(cyl(2.4, 0.5, V(0, 0, L - 0.5)))           # epóxi da traseira
    lens = cyl(1.9, 0.4, V(0, 0, 0.4))
    return body, lens


@_sem_limpar
def _rocker_raw(d, g=0.0, y0=None, y1=None):
    """Balancim (sem furos), com as cotas crescidas de `g` no plano XZ (para o bolso)."""
    yt, t = d["y_t"], d["rk_t"]
    y0 = yt - t / 2 if y0 is None else y0
    y1 = yt + t / 2 if y1 is None else y1
    de, ml = d["d_exit"], d["mod_l"]
    rs = d["mod_d"] / 2 + d["rk_wall"] + g
    # luva em volta do módulo (do plano da boca à traseira)
    p0, p1 = axis_pt(d, 1, de - g), axis_pt(d, 1, de + ml + g)
    sleeve = _cyl(rs, V(p0.X, yt, p0.Z), V(p1.X, yt, p1.Z))
    sleeve = compound(sleeve.intersect(_box(-100, 100, y0, y1, -100, 100)))
    ax0, ax1, az0 = d["arm"]
    px, pz = d["pivot"]
    arm = _box(ax0 - g, ax1 + g, y0, y1, az0 - g, pz)
    boss = cyl(d["pivot_r"] + g, y1 - y0, V(px, y0, pz), Y)
    # alma entre a luva e o braço, abaixo da linha dos fios (que saem pelo eixo, por trás)
    zl = lambda x: x - d["ht"] - 3.0                                            # noqa: E731  (eixo − 2,1 mm)
    xb = px - math.sqrt(d["pivot_r"] ** 2 - 1.6 ** 2) + 0.2                    # canto de cima, dentro do ressalto
    web = _prism_xz([(16.0 - g, 0.4 - g), (px, 0.4 - g), (px, pz), (xb - g, pz + 1.6 + g),
                     (18.5 - g, zl(18.5) + g)], y0, y1)
    # assento plano da mola, em cima da luva
    xs, pw = d["spring_x"], d["pad_w"]
    pad = _box(xs - pw / 2 - g, xs + pw / 2 + g, yt - pw / 2, yt + pw / 2,
               _top_line(d, xs - pw / 2) - 0.5, pad_top(d) + g)
    return _remove_splitter(sleeve.fuse(arm, boss, web, pad))


def _top_line(d, x):
    """z da geratriz de cima da luva do balancim, no plano dos módulos."""
    return x - d["ht"] + (d["mod_d"] / 2 + d["rk_wall"]) * math.sqrt(2)


def pad_top(d):
    return _top_line(d, d["spring_x"] + d["pad_w"] / 2)


def spring_top(d):
    """z do fundo do bolso da mola (em cima), a spring_wall do topo inclinado do bloco."""
    y0 = d["y_blk"][0]
    yf = d["y_t"] - d["spring_d"] / 2 - 0.2
    return d["top"][2] + d["top_slope"] * (yf - y0) - d["spring_wall"]


def _hull2(pts):
    """Fecho convexo 2D (cadeia monótona), anti-horário."""
    pts = sorted(set(pts))
    if len(pts) < 3:
        return pts

    def half(seq):
        h = []
        for q in seq:
            while len(h) >= 2 and ((h[-1][0] - h[-2][0]) * (q[1] - h[-2][1])
                                   - (h[-1][1] - h[-2][1]) * (q[0] - h[-2][0])) <= 0:
                h.pop()
            h.append(q)
        return h
    lo, hi = half(pts), half(reversed(pts))
    return lo[:-1] + hi[:-1]


def _discretize(e, dist):
    """`Edge.discretize(Distance=dist)` do FreeCAD: pontos a cada `dist` de arco, mais o final."""
    c = BRepAdaptor_Curve(e.wrapped)
    a, b = c.FirstParameter(), c.LastParameter()
    ab = GCPnts_UniformAbscissa(c, dist, a, b)
    us = [ab.Parameter(i) for i in range(1, ab.NbPoints() + 1)]
    if us[-1] < b - 1e-9:
        us.append(b)
    return [V(c.Value(u)) for u in us]


def _pocket(d, lz0):
    """Bolso do balancim: fecho convexo da seção (XZ) do balancim nas posições do giro, crescido
    de rk_clr. Os pontos abaixo de z = -2 descem até abaixo do bloco: o bolso abre por baixo do
    braço com parede reta, sem cunha fina."""
    raw = _rocker_raw(d)
    base = []
    for e in raw.edges():
        base += [(q.X, q.Z) for q in _discretize(e, 0.5)]
    piv, rr, c = pivot_pt(d), d["rk_range"], d["rk_clr"]
    pts = []
    for a in (-rr, -rr / 2, 0.0, rr / 2, rr):
        for x, z in base:
            q = piv + (V(x, piv.Y, z) - piv).rotate(Axis.Y, a)
            pts.append((q.X, q.Z))
            if q.Z < -2.0:
                pts.append((q.X, lz0 - 1.5))
    grown = []
    for x, z in pts:
        grown += [(round(x + c * math.cos(k * math.pi / 4), 4), round(z + c * math.sin(k * math.pi / 4), 4))
                  for k in range(8)]
    yt = d["y_t"]
    return _prism_xz(_hull2(grown), yt - d["rk_t"] / 2 - d["rk_yclr"], yt + d["rk_t"] / 2 + d["rk_yclr"])


@_sem_limpar
def rocker(d):
    rk = _rocker_raw(d)
    yt, t = d["y_t"], d["rk_t"]
    p0, p1 = axis_pt(d, 1, d["d_exit"] - 1.0), axis_pt(d, 1, d["d_exit"] + d["mod_l"] + 1.0)
    rk = rk.cut(_cyl(d["bore_d"] / 2, p0, p1))
    px, pz = d["pivot"]
    rk = rk.cut(cyl(d["pin_d"] / 2, t + 2, V(px, yt - t / 2 - 1, pz), Y))
    return _remove_splitter(rk)


def _rot(shape, d, deg):
    return rotated(shape, Y, deg, pivot_pt(d))


@_sem_limpar
def _sweep(shape, d, n=4):
    """União de `shape` girado em torno do pino de -rk_range a +rk_range (n passos)."""
    rr = d["rk_range"]
    cs = [_rot(shape, d, -rr + 2 * rr * i / n) for i in range(n + 1)]
    return _remove_splitter(cs[0].fuse(*cs[1:]))


@_sem_limpar
def _bay(d, s):
    """Vão atrás do módulo do lado s: estádio no plano XZ (raio bay_r, ao longo do eixo), da largura
    do bolso do balancim em Y, para o canal dos fios sair dele sem deixar lasca."""
    tb, r = d["d_exit"] + d["mod_l"], d["bay_r"]
    y0 = d["y_t"] - d["rk_t"] / 2 - d["rk_yclr"]
    y1 = d["y_t"] + d["rk_t"] / 2 + d["rk_yclr"]
    a, b = axis_pt(d, s, tb), axis_pt(d, s, tb + d["bay_l"])
    n = (b - a).cross(Y).normalized()
    rect = _prism_xz([(q.X, q.Z) for q in (a + n * r, b + n * r, b - n * r, a - n * r)], y0, y1)
    ends = [cyl(r, y1 - y0, V(q.X, y0, q.Z), Y) for q in (a, b)]
    return _remove_splitter(rect.fuse(*ends))


def window(d=None):
    """Recorte da janela na chapa (local): x0, x1, y0, y1."""
    d = dict(FP, **(d or {}))
    x0, x1, _ = d["top"]
    y0, y1 = d["y_blk"]
    c = d["win_clr"]
    return x0 - c, x1 + c, y0 - c, y1 + c


def wire_path(d, s):
    """Pontos do canal dos fios do lado s: traseira do módulo -> lingueta."""
    tb = d["d_exit"] + d["mod_l"]
    e0 = axis_pt(d, s, tb - 0.3)
    e1 = axis_pt(d, s, tb + d["bay_l"] - 1.5)                    # centro do vão
    wy, wz = d["wire_y"], d["wire_z"]
    return [e0, e1, V(e1.X, wy, e1.Z), V(e1.X, wy, wz), V(d["x_c"], wy, wz), V(d["x_c"], d["tongue"][2], wz)]


@_sem_limpar
def parts(d=None):
    d = dict(FP, **(d or {}))
    yt = d["y_t"]
    y0, y1 = d["y_blk"]
    tx0, tx1, tz1 = d["top"]
    lx0, lx1, lz0 = d["low"]
    k = d["top_slope"]
    top = extrude(poly_face([V(tx0, y0, 0), V(tx0, y1, 0), V(tx0, y1, tz1 + k * (y1 - y0)),
                             V(tx0, y0, tz1)]), V(tx1 - tx0, 0, 0))
    blk = top.fuse(_box(lx0, lx1, y0, y1, lz0, 0.0))
    gx0, gx1, gy1, gt = d["tongue"]
    blk = blk.fuse(_box(gx0, gx1, y1 - 0.5, gy1, -gt, 0.0))

    de, ml = d["d_exit"], d["mod_l"]
    hw = {}                                                   # ferragens: nome -> [formas]

    def add(nm, sh):
        hw.setdefault(nm, []).append(sh)

    # ---- rebaixo em V sob os feixes (faces perpendiculares aos feixes)
    c = math.sqrt(2) * d["notch_t"] - d["ht"]
    zb = lz0 - 1.0
    hx = c - zb
    blk = blk.cut(_prism_xz([(d["x_c"] - hx, zb), (d["x_c"] + hx, zb), (d["x_c"], c)], y0 - 1, d["notch_y1"]))

    # ---- módulos, furos e saídas dos feixes
    mods, lenses, rays = [], [], []
    body, lens = laser_module(d)
    for s in (-1, 1):
        tgt, u = frame(d, s)
        p = lambda t: tgt - u * t                                       # noqa: E731
        hole = _cyl(d["beam_hole"], p(-8.0), p(de + 0.5))        # começa bem abaixo do bloco
        if s < 0:
            blk = blk.cut(_cyl(d["bore_d"] / 2, p(de), p(de + ml + 0.6)))   # referência: colado no bloco
            blk = blk.cut(hole)
        else:                                                            # balancim: saída varre o giro
            blk = blk.cut(_sweep(hole, d))
        mods.append(_orient(body, p(de), -u))
        lenses.append(_orient(lens, p(de), -u))
        rays.append(_cyl(0.4, p(0.0), p(de)))
        # vão atrás do módulo (o da direita fica dentro do bolso do balancim) + canal dos fios
        if s < 0:
            blk = blk.cut(_bay(d, s))
        for a, b in zip(wire_path(d, s), wire_path(d, s)[1:]):
            blk = blk.cut(_cyl(d["wire_r"], a, b))
            blk = blk.cut(Solid.make_sphere(d["wire_r"], Plane(origin=b)))
    gy = d["tongue"][2]
    blk = blk.cut(_cyl(d["wire_r"], V(d["x_c"], gy - 1.0, d["wire_z"]), V(d["x_c"], gy + 1.0, d["wire_z"])))

    # ---- bolso do balancim (aberto por baixo do braço)
    blk = blk.cut(_pocket(d, lz0))
    ax0, ax1, az0 = d["arm"]

    # ---- pino do balancim: M3 x 18 pela frente (cabeça rebaixada), inserto na face de trás
    px, pz = d["pivot"]
    blk = blk.cut(cyl(d["pin_d"] / 2, y1 - y0, V(px, y0, pz), Y))
    blk = blk.cut(cyl(3.0, 3.2, V(px, y0, pz), Y))
    blk = blk.cut(cyl(2.0, 5.7, V(px, y1 - 5.7, pz), Y))
    add("Pivot_M3x18_DIN912", _orient(din912(d["pin_l"]), V(px, y0 + 3.2, pz), -Y))
    add("Insert_M3", _orient(insert_m3(), V(px, y1, pz), Y))

    # ---- ajuste: inserto na face direita da parte de baixo, M3 x 12 até o braço
    za = d["adj_z"]
    blk = blk.cut(_cyl(2.0, V(lx1 - 5.7, yt, za), V(lx1 + 0.1, yt, za)))
    blk = blk.cut(_cyl(1.6, V(ax1, yt, za), V(lx1, yt, za)))
    add("Insert_M3", _orient(insert_m3(), V(lx1, yt, za), V(1, 0, 0)))
    tip = ax1 + 0.05
    add("Adj_M3x12_DIN912", _orient(din912(d["adj_l"]), V(tip + d["adj_l"], yt, za), V(1, 0, 0)))
    # ---- mola em pé sobre o assento da luva, num bolso que sobe do bolso do balancim
    xs, pt, st = d["spring_x"], pad_top(d), spring_top(d)
    blk = blk.cut(cyl(d["spring_d"] / 2 + 0.2, st - pt + 2.0, V(xs, yt, pt - 2.0)))
    add("Spring_5x8", _orient(spring(od=d["spring_d"], L=st - pt - 0.1), V(xs, yt, pt + 0.05), V(0, 0, 1)))

    # ---- fixação na chapa: 2 M3 x 6 de baixo pela lingueta
    cbd, cbh = d["screw_cb"]
    for x, y in d["screws"]:
        blk = blk.cut(cyl(1.7, gt, V(x, y, -gt)))
        blk = blk.cut(cyl(cbd / 2, cbh, V(x, y, -gt)))
        add("Scr_M3x6_DIN912", _orient(din912(6.0), V(x, y, -gt + cbh), V(0, 0, -1)))
    blk = _remove_splitter(blk)

    # ---- fios (par vermelho/preto) e cabo de 2 vias
    wires = []
    for s in (-1, 1):
        pts = wire_path(d, s)
        for o in (-0.55, 0.55):
            off = V(o, o, o) * (1 / math.sqrt(3))
            wires.append(route([q + off for q in pts], 0.45))
    cable = cyl(d["cable_d"] / 2, d["cable_show"], V(d["x_c"], gy, d["wire_z"]), Y)

    tgt, _ = frame(d, 1)
    spot = cyl(1.0, 0.05, tgt)
    out = [
        ("FocusPtr_Block_print", blk, "print2"),
        ("FocusPtr_Rocker_print", rocker(d), "print"),
        ("FocusPtr_Laser650", compound(mods), "brass"),
        ("FocusPtr_Lens", compound(lenses), "glass"),
        ("FocusPtr_Wires", compound(wires), "wire"),
        ("FocusPtr_Cable", cable, "black"),
    ]
    col = dict(Pivot_M3x18_DIN912="black", Adj_M3x12_DIN912="black", Insert_M3="brass",
               Spring_5x8="steel", Scr_M3x6_DIN912="black")
    out += [(f"FocusPtr_{k}", compound(v), col[k]) for k, v in hw.items()]
    out.append(("Beam_FocusPtr", compound(rays + [spot]), "red"))
    return out
