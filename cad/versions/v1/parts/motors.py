"""Motores."""
import FreeCAD as App
import Part

V = App.Vector


def nema17(length=40.0):
    """NEMA17 com eixo apontando para +Z; face frontal em z=0, corpo em z<0.

    Retorna (corpo, eixo_e_ressalto)."""
    a, ch = 42.3, 4.0
    h = a / 2
    oct_pts = [(-h + ch, -h), (h - ch, -h), (h, -h + ch), (h, h - ch),
               (h - ch, h), (-h + ch, h), (-h, h - ch), (-h, -h + ch)]
    face = Part.Face(Part.makePolygon([V(x, y, 0) for x, y in oct_pts] + [V(oct_pts[0][0], oct_pts[0][1], 0)]))
    body = face.extrude(V(0, 0, -length))
    for z in (-8.0, -length + 8.0):     # sulcos entre tampas e pacote de lâminas
        ring = face.extrude(V(0, 0, -0.8))
        ring.translate(V(0, 0, z + 0.4))
        inner = Part.makeBox(a - 1.2, a - 1.2, 0.8, V(-(a - 1.2) / 2, -(a - 1.2) / 2, z - 0.4))
        body = body.cut(ring.cut(inner))
    for sx in (-1, 1):
        for sy in (-1, 1):
            body = body.cut(Part.makeCylinder(1.5, 4.5, V(sx * 15.5, sy * 15.5, -4.5)))
    boss = Part.makeCylinder(11.0, 2.0)
    shaft = Part.makeCylinder(2.5, 24.0)
    shaft = shaft.cut(Part.makeBox(5, 5, 15, V(-2.5, 2.0, 9.0)))   # chato em D
    return body, boss.fuse(shaft)
