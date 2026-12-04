"""Fixações para perfil 2020: cantoneira, porca T deslizante, parafuso M5.

Frame local de uma junta em L (usado por `corner_joint_2020`):
    - superfície A: plano z=0, perfil A em z<0
    - superfície B: plano y=0, perfil B em y<0
    - cantoneira no quadrante y>0, z>0; largura ao longo de X, centrada em x=0
    - furo da perna A em (x=0, y=hole), furo da perna B em (x=0, z=hole)
`axis_a` ('x' | 'y') e `axis_b` ('x' | 'z') dizem em qual eixo local corre o
rasgo de cada perfil — define a orientação da porca T.
"""
import math

import FreeCAD as App
import Part

from ._util import placed, poly_face
from .profiles import P2020

V = App.Vector

BRACKET_2020 = dict(width=20.0, leg=20.0, t=4.0, cheek_t=2.5, hole=10.0, hole_d=5.5)
TNUT_M5 = dict(length=10.0, top_w=10.0, bottom_w=6.0, d0=1.9, d_flat=3.0, d1=5.0, hole_d=5.0)
ISO7380_M5 = dict(d=5.0, head_d=9.5, head_h=2.75)
DIN912_M5 = dict(d=5.0, head_d=8.5, head_h=5.0, hex=4.0, hex_depth=2.5)
DIN912 = {3.0: dict(d=3.0, head_d=5.5, head_h=3.0, hex=2.5, hex_depth=1.3), 5.0: DIN912_M5}
DIN125 = {3.0: dict(d_in=3.2, d_out=7.0, t=0.5), 5.0: dict(d_in=5.3, d_out=10.0, t=1.0)}
DIN934 = {3.0: dict(s=5.5, m=2.4)}
DIN7991 = {3.0: dict(d=3.0, head_d=6.0, hex=2.0, hex_depth=1.2)}   # cabeça escareada 90°
CSK_M3 = dict(top_d=6.4, hole_d=3.4)                                # escareado 90° na chapa


def corner_bracket_2020():
    """Cantoneira 2020 (tipo fundida) com duas abas laterais triangulares."""
    b = BRACKET_2020
    w, L, t, ct = b["width"], b["leg"], b["t"], b["cheek_t"]
    leg_a = Part.makeBox(w, L, t, V(-w / 2, 0, 0))
    leg_b = Part.makeBox(w, t, L, V(-w / 2, 0, 0))
    shape = leg_a.fuse(leg_b)
    for x0 in (-w / 2, w / 2 - ct):
        tri = poly_face([(x0, 0, 0), (x0, L, 0), (x0, 0, L)]).extrude(V(ct, 0, 0))
        shape = shape.fuse(tri)
    shape = shape.removeSplitter()
    r = b["hole_d"] / 2
    shape = shape.cut(Part.makeCylinder(r, t, V(0, b["hole"], 0), V(0, 0, 1)))
    shape = shape.cut(Part.makeCylinder(r, t, V(0, 0, b["hole"]), V(0, 1, 0)))
    return shape


def _tnut_section():
    """Seção (s = transversal ao rasgo, d = profundidade dentro do perfil)."""
    n = TNUT_M5
    tw, bw = n["top_w"] / 2, n["bottom_w"] / 2
    return [(-tw, n["d0"]), (tw, n["d0"]), (tw, n["d_flat"]), (bw, n["d1"]),
            (-bw, n["d1"]), (-tw, n["d_flat"])]


def tnut_m5(axis, surface, hole_pos):
    """Porca T M5 deslizante para rasgo 6, no frame local da junta.

    surface: 'A' (z=0, entra em -z) ou 'B' (y=0, entra em -y)
    axis:    eixo local do rasgo
    hole_pos: posição do furo na perna (distância do canto)
    """
    n = TNUT_M5
    L = n["length"]
    sec = _tnut_section()
    if surface == "A":
        if axis == "y":       # rasgo ao longo de y, transversal = x
            pts = [(s, hole_pos - L / 2, -d) for s, d in sec]
            body = poly_face(pts).extrude(V(0, L, 0))
        else:                 # rasgo ao longo de x, transversal = y
            pts = [(-L / 2, hole_pos + s, -d) for s, d in sec]
            body = poly_face(pts).extrude(V(L, 0, 0))
        hole = Part.makeCylinder(n["hole_d"] / 2, 10, V(0, hole_pos, -8), V(0, 0, 1))
    else:
        if axis == "z":       # rasgo ao longo de z, transversal = x
            pts = [(s, -d, hole_pos - L / 2) for s, d in sec]
            body = poly_face(pts).extrude(V(0, 0, L))
        else:                 # rasgo ao longo de x, transversal = z
            pts = [(-L / 2, -d, hole_pos + s) for s, d in sec]
            body = poly_face(pts).extrude(V(L, 0, 0))
        hole = Part.makeCylinder(n["hole_d"] / 2, 10, V(0, -8, hole_pos), V(0, 1, 0))
    return body.cut(hole)


def iso7380_m5(length):
    """Parafuso cabeça abaulada ISO 7380 M5, eixo +Z, cabeça apoiada em z=0
    (cabeça em z>0, haste em z∈[-length,0]). Sextavado interno não modelado."""
    s = ISO7380_M5
    head = Part.makeSphere(s["head_d"] / 2 * 1.15, V(0, 0, s["head_h"] - s["head_d"] / 2 * 1.15))
    head = head.common(Part.makeCylinder(s["head_d"] / 2, s["head_h"]))
    shank = Part.makeCylinder(s["d"] / 2, length, V(0, 0, -length))
    return head.fuse(shank)


def corner_joint_2020(axis_a, axis_b, screw_len=8.0):
    """Cantoneira + 2 parafusos ISO 7380 M5 + 2 porcas T, no frame local.

    Retorna dict(bracket=, screws=[...], tnuts=[...])."""
    b = BRACKET_2020
    h, t = b["hole"], b["t"]
    br = corner_bracket_2020()
    sa = iso7380_m5(screw_len)
    sa.translate(V(0, h, t))
    sb = iso7380_m5(screw_len)
    sb.rotate(V(0, 0, 0), V(1, 0, 0), -90)      # +Z -> +Y
    sb.translate(V(0, t, h))
    na = tnut_m5(axis_a, "A", h)
    nb = tnut_m5(axis_b, "B", h)
    return dict(bracket=br, screws=[sa, sb], tnuts=[na, nb])


def check_screw_depth(screw_len=8.0):
    """Profundidade que a haste entra no perfil (deve ser < profundidade do rasgo)."""
    return screw_len - BRACKET_2020["t"], P2020["slot_depth"]


def din912_m5(length):
    """Parafuso Allen cabeça cilíndrica DIN 912 M5, mesmo frame do iso7380_m5."""
    return din912(5.0, length)


def din912(d, length):
    """Parafuso Allen cabeça cilíndrica DIN 912 (M3 ou M5): cabeça apoiada em z=0, haste em -Z."""
    s = DIN912[d]
    head = Part.makeCylinder(s["head_d"] / 2, s["head_h"])
    r = s["hex"] / math.sqrt(3)
    hexf = poly_face([(r * math.cos(math.radians(60 * k)), r * math.sin(math.radians(60 * k)),
                       s["head_h"] - s["hex_depth"]) for k in range(6)])
    head = head.cut(hexf.extrude(V(0, 0, s["hex_depth"])))
    return head.fuse(Part.makeCylinder(s["d"] / 2, length, V(0, 0, -length)))


def din7991(d, length):
    """Parafuso Allen cabeça escareada 90° DIN 7991: topo da cabeça em z=0, corpo em -Z.
    `length` é o comprimento total (inclui a cabeça), como na norma."""
    s = DIN7991[d]
    hk = (s["head_d"] - s["d"]) / 2                   # altura do cone a 90°
    head = Part.makeCone(s["d"] / 2, s["head_d"] / 2, hk, V(0, 0, -hk))
    r = s["hex"] / math.sqrt(3)
    hexf = poly_face([(r * math.cos(math.radians(60 * k)), r * math.sin(math.radians(60 * k)),
                       -s["hex_depth"]) for k in range(6)])
    head = head.cut(hexf.extrude(V(0, 0, s["hex_depth"])))
    return head.fuse(Part.makeCylinder(s["d"] / 2, length - hk, V(0, 0, -length)))


def countersink_cut(top, t, slot=0.0, csk=CSK_M3):
    """Furo passante com escareado 90° numa chapa de espessura `t` (topo em `top`, um Vector).
    `slot` > 0 faz o furo e o escareado oblongos em X (±slot), para ajuste."""
    rt, rh = csk["top_d"] / 2, csk["hole_d"] / 2
    h = rt - rh
    z0 = top.z - t
    def one(dx):
        c = Part.makeCone(rh, rt, h, V(top.x + dx, top.y, top.z - h))
        return c.fuse(Part.makeCylinder(rh, t, V(top.x + dx, top.y, z0)))
    if slot <= 0:
        return one(0.0)
    sec = poly_face([(top.x - slot, top.y - rt, top.z), (top.x - slot, top.y + rt, top.z),
                     (top.x - slot, top.y + rh, top.z - h), (top.x - slot, top.y - rh, top.z - h)])
    wedge = sec.extrude(V(2 * slot, 0, 0))
    bar = Part.makeBox(2 * slot, 2 * rh, t, V(top.x - slot, top.y - rh, z0))
    return one(-slot).fuse([one(slot), wedge, bar]).removeSplitter()


def _frame(nrm, slot_dir):
    w, v = V(*nrm), V(*slot_dir)
    return v.cross(w), v, w


def slot_screw(origin, nrm, slot_dir, length, kind="iso7380", seat=0.0):
    """Parafuso M5 + porca T num rasgo de 2020.

    origin:   ponto na face do perfil, no centro do rasgo
    nrm:      normal da face, saindo do perfil (eixo do parafuso, cabeça para fora)
    slot_dir: direção do rasgo (orienta a porca T)
    seat:     altura do apoio da cabeça acima da face (espessura da peça presa)
    Retorna (parafuso, porca)."""
    u, v, w = _frame(nrm, slot_dir)
    sc = din912_m5(length) if kind == "din912" else iso7380_m5(length)
    sc.translate(V(0, 0, seat))
    return placed(sc, origin, u, v, w), placed(tnut_m5("y", "A", 0.0), origin, u, v, w)


def slot_screw_washer(origin, nrm, slot_dir, length, seat=0.0):
    """DIN 912 M5 + arruela DIN 125 (sobre a peça impressa) + porca T num rasgo de 2020.

    seat: espessura da peça presa (a arruela assenta em seat, a cabeça em seat + t).
    Retorna (parafuso, porca, arruela)."""
    u, v, w = _frame(nrm, slot_dir)
    t = DIN125[5.0]["t"]
    sc = din912(5.0, length)
    sc.translate(V(0, 0, seat + t))
    ws = washer_din125(5.0)
    ws.translate(V(0, 0, seat))
    return (placed(sc, origin, u, v, w), placed(tnut_m5("y", "A", 0.0), origin, u, v, w),
            placed(ws, origin, u, v, w))


# ---------------------------------------------------------------- mão francesa
BRACE_BOLT = dict(seat=11.0, length=16.0, cbore_d=10.0)
BRACE_PLATE = dict(t=5.0, strip=18.0, along=35.0, hole_s=25.0, screw_len=10.0)


def brace_end_bolt(end, nrm, slot_dir):
    """Fixação "M5 passante": DIN 912 M5x16 atravessa a ponta da mão francesa,
    perpendicular à face de apoio, até uma porca T no rasgo dessa face.
    A cabeça assenta num rebaixo Ø10 aberto pela face externa da mão francesa.

    end: centro da ponta (na face de apoio); nrm: normal da face de apoio.
    Retorna dict(cut=ferramenta a subtrair da mão francesa, screw=, tnut=)."""
    b = BRACE_BOLT
    E, n = V(*end), V(*nrm)
    hole = Part.makeCylinder(2.75, b["seat"] + 0.5, E - n * 0.5, n)
    cbore = Part.makeCylinder(b["cbore_d"] / 2, 30.0, E + n * b["seat"], n)
    sc, tn = slot_screw(E, n, slot_dir, b["length"], "din912", b["seat"])
    return dict(cut=hole.fuse(cbore), screw=sc, tnut=tn)


def brace_plates(corner, d1, d2, leg, side):
    """Fixação "placa impressa 45°": uma placa de 5 mm em cada ponta da mão
    francesa, na face lateral (`side`, normal saindo da lateral), presa por
    ISO 7380 M5x10 + porca T no rasgo lateral do apoio e no da mão francesa.

    Mesmos corner/d1/d2/leg de profiles.brace_2020.
    Retorna [ponta_1, ponta_2], cada uma dict(plate=, screws=[(origem, rasgo)])
    — as origens já estão na face lateral; use slot_screw(..., nrm=side)."""
    k = BRACE_PLATE
    C, a, b, s = V(*corner), V(*d1), V(*d2), V(*side)
    base = C + s * 10.0                      # plano da face lateral
    t, st, al = k["t"], k["strip"], k["along"]

    def P(p, q):
        return base + a * p + b * q

    def plate(support, end, ax):
        """support: retângulo (p0,p1,q0,q1) sobre o apoio; end: (p,q) da ponta;
        ax: direção (dp,dq) do eixo da mão francesa saindo da ponta."""
        p0, p1, q0, q1 = support
        rect = poly_face([P(p0, q0), P(p1, q0), P(p1, q1), P(p0, q1)]).extrude(s * t)
        dp, dq = ax
        mp, mq = abs(dq), abs(dp)               # perpendicular ao eixo (no plano)
        ep, eq = end
        c = [(ep + mp * 10, eq + mq * 10), (ep - mp * 10, eq - mq * 10)]
        c += [(c[1][0] + dp * al, c[1][1] + dq * al), (c[0][0] + dp * al, c[0][1] + dq * al)]
        strip = poly_face([P(*x) for x in c]).extrude(s * t)
        return rect.fuse(strip).removeSplitter()

    r = 1 / math.sqrt(2)
    out = []
    # ponta 1: na face 1 (contém d1), mão francesa sai na direção (-d1 + d2)
    sh = plate((leg - st, leg + st, -20.0, 0.0), (leg, 0.0), (-r, r))
    holes = [((leg, -10.0), a), ((leg - r * k["hole_s"], r * k["hole_s"]), (b - a) * r)]
    out.append((sh, holes))
    # ponta 2: na face 2 (contém d2), mão francesa sai na direção (d1 - d2)
    sh = plate((-20.0, 0.0, leg - st, leg + st), (0.0, leg), (r, -r))
    holes = [((-10.0, leg), b), ((r * k["hole_s"], leg - r * k["hole_s"]), (a - b) * r)]
    out.append((sh, holes))

    res = []
    for sh, holes in out:
        scr = []
        for (p, q), sd in holes:
            o = P(p, q)
            sh = sh.cut(Part.makeCylinder(2.75, t, o, s))
            scr.append((o, sd))
        res.append(dict(plate=sh, screws=scr))
    return res


# ---------------------------------------------------------------- esquadro impresso
PRINTED_GUSSET = dict(leg=70.0, width=20.0, t=6.0, wall=6.0, holes=(12.0, 50.0), screw_len=10.0)


def printed_gusset(corner, d1, d2, leg=None):
    """Mão francesa impressa: triângulo vazado no canto entre duas faces de 2020.

    corner: canto interno onde as faces se encontram, no plano médio dos perfis
    d1, d2: direções ao longo de cada face, afastando-se do canto (face 1 tem normal
            d2, face 2 tem normal d1)
    Abas de espessura t apoiadas nas faces, diagonal de espessura `wall`, largura
    `width` ao longo de d1 × d2. Dois furos M5 por aba (rasgo central do perfil);
    a janela interna dá acesso às cabeças.
    Retorna dict(shape=, screws=[(origem_na_face, normal, direção_do_rasgo)])."""
    k = PRINTED_GUSSET
    L = leg or k["leg"]
    t, w, wall = k["t"], k["width"], k["wall"]
    C, a, b = V(*corner), V(*d1), V(*d2)
    n = a.cross(b)

    def P(p, q):
        return C + a * p + b * q - n * (w / 2)

    outer = poly_face([P(0, 0), P(L, 0), P(0, L)]).extrude(n * w)
    m = L - wall * math.sqrt(2) - t
    inner = poly_face([P(t, t), P(m, t), P(t, m)]).extrude(n * w)
    sh = outer.cut(inner)
    screws = []
    for h in k["holes"]:
        o1 = C + a * h                       # aba na face 1 (normal b)
        sh = sh.cut(Part.makeCylinder(2.75, t, o1, b))
        screws.append((o1, b, a))
        o2 = C + b * h                       # aba na face 2 (normal a)
        sh = sh.cut(Part.makeCylinder(2.75, t, o2, a))
        screws.append((o2, a, b))
    return dict(shape=sh.removeSplitter(), screws=screws)


def washer_din125(d):
    """Arruela lisa DIN 125 (M3 ou M5): apoio em z=0, espessura em +Z."""
    w = DIN125[d]
    return Part.makeCylinder(w["d_out"] / 2, w["t"]).cut(Part.makeCylinder(w["d_in"] / 2, w["t"]))


def nut_din934(d):
    """Porca sextavada DIN 934 (M3): apoio em z=0, altura em +Z, um vértice em +X."""
    n = DIN934[d]
    rc = n["s"] / math.sqrt(3)
    hexf = poly_face([(rc * math.cos(math.radians(60 * k)), rc * math.sin(math.radians(60 * k)), 0)
                      for k in range(6)])
    return hexf.extrude(V(0, 0, n["m"])).cut(Part.makeCylinder(d / 2, n["m"]))
