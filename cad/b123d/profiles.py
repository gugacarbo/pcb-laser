"""Perfis de alumínio estrutural (build123d; porta de cad/parts/profiles.py)."""
import math

from build123d import Face, Wire

from _comum import V, box, compound, extrude, placed, poly_face, rotated

# Perfil 2020 B-type, rasgo 6
P2020 = dict(
    size=20.0, corner_r=1.5,
    slot_open=6.2,      # abertura do rasgo
    lip=1.8,            # espessura da aba
    cavity_w=11.0,      # largura da cavidade logo abaixo da aba
    cavity_flat=3.0,    # profundidade até onde a cavidade é reta
    slot_depth=6.1,     # profundidade total do rasgo
    slot_bottom_w=5.6,  # largura no fundo do rasgo
    core_hole=4.2,      # furo central (rosca M5)
)

_FACE_CACHE = None


def profile_2020_face():
    """Seção 20x20 centrada na origem, no plano XY."""
    global _FACE_CACHE
    if _FACE_CACHE is not None:
        return _FACE_CACHE
    p = P2020
    h = p["size"] / 2
    sq = box(p["size"], p["size"], 1, (-h, -h, 0))
    sq = sq.fillet(p["corner_r"], [e for e in sq.edges() if abs((e @ 0).Z - (e @ 1).Z) > 0.5])
    face = [f for f in sq.faces() if abs(f.center().Z) < 1e-6][0]
    so, cw, bw = p["slot_open"] / 2, p["cavity_w"] / 2, p["slot_bottom_w"] / 2
    lip, cf, sd = p["lip"], p["cavity_flat"], p["slot_depth"]
    slot = [(h + 0.5, so), (h - lip, so), (h - lip, cw), (h - cf, cw), (h - sd, bw),
            (h - sd, -bw), (h - cf, -cw), (h - lip, -cw), (h - lip, -so), (h + 0.5, -so)]
    cut = poly_face([(x, y, 0) for x, y in slot])
    for k in range(4):
        face = face.cut(rotated(cut, (0, 0, 1), 90 * k))
    face = face.cut(Face(Wire.make_circle(p["core_hole"] / 2)))
    _FACE_CACHE = face
    return face


def brace_2020(corner, d1, d2, leg):
    """Mão francesa: perfil 2020 a 45° com as pontas em meia-esquadria,
    apoiado em duas faces perpendiculares.

    corner: canto interno onde as duas faces se encontram, no plano médio da peça
    d1, d2: direções unitárias ao longo de cada face, afastando-se do canto
    leg:    distância do canto até onde a linha de centro toca cada face
    A espessura de 20 mm fica ao longo de n = d1 × d2.
    """
    C = V(*corner)
    a, b = V(*d1), V(*d2)
    n = a.cross(b)
    w = (a + b) * (1 / math.sqrt(2))
    u = (b - a) * (1 / math.sqrt(2))
    length = leg * math.sqrt(2) + 40.0
    prism = extrude(profile_2020_face(), (0, 0, length))
    prism = prism.translate(V(0, 0, -length / 2))
    mid = C + (a + b) * (leg / 2)
    prism = placed(prism, mid, n, w, u)          # x->n, y->w, z->u (base destra)
    limite = box(leg + 30, leg + 30, 20, (0, 0, -10))
    limite = placed(limite, C, a, b, n)
    r = prism.intersect(limite)                  # ShapeList
    return r[0] if len(r) == 1 else compound(r)


def extrusion_2020(length, axis):
    """Perfil 2020 com canto mínimo na origem: seção em [0,20]² e
    comprimento [0,length] ao longo de `axis` ('X', 'Y' ou 'Z')."""
    s = extrude(profile_2020_face(), (0, 0, length))
    s = s.translate(V(10, 10, 0))
    if axis == "Y":
        s = rotated(s, (1, 0, 0), -90)          # Z->Y
        s = s.translate(V(0, 0, 20))
    elif axis == "X":
        s = rotated(s, (0, 1, 0), 90)           # Z->X
        s = s.translate(V(0, 0, 20))
    return s
