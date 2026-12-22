"""Motores (build123d; porta de cad/parts/motors.py)."""
from _comum import box, cyl, extrude, moved, poly_face


def nema17(length=40.0):
    """NEMA17 com eixo apontando para +Z; face frontal em z=0, corpo em z<0.

    Retorna (corpo, eixo_e_ressalto)."""
    a, ch = 42.3, 4.0
    h = a / 2
    face = poly_face([(x, y, 0) for x, y in (
        (-h + ch, -h), (h - ch, -h), (h, -h + ch), (h, h - ch),
        (h - ch, h), (-h + ch, h), (-h, h - ch), (-h, -h + ch))])
    body = extrude(face, (0, 0, -length))
    for z in (-8.0, -length + 8.0):     # sulcos entre tampas e pacote de lâminas
        ring = moved(extrude(face, (0, 0, -0.8)), 0, 0, z + 0.4)
        inner = box(a - 1.2, a - 1.2, 0.8, (-(a - 1.2) / 2, -(a - 1.2) / 2, z - 0.4))
        body = body.cut(ring.cut(inner))
    body = body.cut(*[cyl(1.5, 4.5, (sx * 15.5, sy * 15.5, -4.5)) for sx in (-1, 1) for sy in (-1, 1)])
    shaft = cyl(2.5, 24.0).cut(box(5, 5, 15, (-2.5, 2.0, 9.0)))   # chato em D
    return body, cyl(11.0, 2.0).fuse(shaft)
