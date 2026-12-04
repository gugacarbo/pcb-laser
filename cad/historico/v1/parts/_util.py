"""Utilidades geométricas compartilhadas pelas peças."""
import FreeCAD as App
import Part

V = App.Vector


def poly_face(pts):
    """Face plana a partir de uma lista de tuplas (x, y, z)."""
    return Part.Face(Part.makePolygon([V(*p) for p in pts] + [V(*pts[0])]))


def rotated(shape, axis, deg, center=V(0, 0, 0)):
    s = shape.copy()
    s.rotate(center, axis, deg)
    return s


def moved(shape, x, y, z):
    s = shape.copy()
    s.translate(V(x, y, z))
    return s


def placed(shape, origin, u, v, w):
    """Leva `shape` do frame local para o mundo: X local -> u, Y local -> v,
    Z local -> w (vetores unitários, base ortonormal destra), origem -> origin."""
    m = App.Matrix(u[0], v[0], w[0], origin[0],
                   u[1], v[1], w[1], origin[1],
                   u[2], v[2], w[2], origin[2],
                   0, 0, 0, 1)
    s = shape.copy()
    s.Placement = App.Placement(m).multiply(s.Placement)
    return s
