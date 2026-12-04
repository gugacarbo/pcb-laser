"""Utilidades geométricas compartilhadas pelas peças."""
import FreeCAD as App
import Part

from ._cache import disk_cached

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


def _edge_kind(shape, e, u, w, probe):
    """Convexa (+1), côncava (-1) ou plana/tangente (0), testando 4 pontos em diagonal."""
    m = e.valueAt((e.FirstParameter + e.LastParameter) / 2)
    n = sum(shape.isInside(m + u * (su * probe) + w * (sw * probe), 1e-7, True)
            for su in (-1, 1) for sw in (-1, 1))
    return {1: 1, 3: -1}.get(n, 0), m


@disk_cached                                      # lento (isInside por aresta): cache em .cache/geometria/
def round_edges(shape, axis, radius_fn, probe=0.2):
    """Arredonda as arestas retas paralelas a `axis` (perfil extrudado).

    radius_fn(ponto_médio, côncava) -> raio (0 = deixa viva). As arestas são agrupadas por
    raio, do maior para o menor, e reconhecidas de novo a cada passo. Devolve
    (forma, pontos que não arredondaram)."""
    axis = V(axis).normalize()
    u = V(1, 0, 0) if abs(axis.x) < 0.9 else V(0, 1, 0)
    u = (u - axis * u.dot(axis)).normalize()
    w = axis.cross(u)

    def pick(shp):
        out = {}
        for e in shp.Edges:
            try:
                if e.Curve.__class__.__name__ not in ("Line", "LineSegment"):
                    continue
            except TypeError:                          # curva que o Python não expõe
                continue
            d = e.Vertexes[-1].Point - e.Vertexes[0].Point
            if d.Length < 1e-6 or abs(abs(d.normalize().dot(axis)) - 1) > 1e-6:
                continue
            k, m = _edge_kind(shp, e, u, w, probe)
            if k == 0:
                continue
            r = radius_fn(m, k < 0)
            if r > 0:
                out.setdefault(round(r, 3), []).append(e)
        return out

    failed = []
    done = set()
    while True:
        groups = {r: es for r, es in pick(shape).items() if r not in done}
        if not groups:
            break
        r = max(groups)
        done.add(r)
        try:
            new = shape.makeFillet(r, groups[r])
            if not new.isValid():
                raise ValueError("forma inválida")
            shape = new
        except Exception:
            for e in groups[r]:                       # uma a uma: guarda as que falharem
                try:
                    new = shape.makeFillet(r, [shape.Edges[_same_edge(shape, e)]])
                    if not new.isValid():
                        raise ValueError("forma inválida")
                    shape = new
                except Exception:
                    failed.append((r, e.valueAt(e.FirstParameter)))
    return shape, failed


def _same_edge(shape, e):
    a, b = e.Vertexes[0].Point, e.Vertexes[-1].Point
    for i, f in enumerate(shape.Edges):
        p, q = f.Vertexes[0].Point, f.Vertexes[-1].Point
        if ((p - a).Length < 1e-6 and (q - b).Length < 1e-6) or ((p - b).Length < 1e-6 and (q - a).Length < 1e-6):
            return i
    raise ValueError("aresta não encontrada")


def rounded_box(x0, x1, y0, y1, z0, z1, r, axis="Y"):
    """Caixa com as arestas paralelas a `axis` arredondadas (ferramenta de janela)."""
    b = Part.makeBox(x1 - x0, y1 - y0, z1 - z0, V(x0, y0, z0))
    ax = dict(X=V(1, 0, 0), Y=V(0, 1, 0), Z=V(0, 0, 1))[axis]
    es = [e for e in b.Edges if abs(abs((e.Vertexes[1].Point - e.Vertexes[0].Point).normalize().dot(ax)) - 1) < 1e-9]
    return b.makeFillet(r, es) if r > 0 else b
