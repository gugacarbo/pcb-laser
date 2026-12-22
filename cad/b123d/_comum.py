"""Utilidades comuns das peças em build123d (equivalente a `cad/parts/_util.py`, sem FreeCAD).

Funções puras: nenhuma altera a forma recebida. Vetores são `build123d.Vector` (.X/.Y/.Z).
"""
import os
import sys

from build123d import Compound, Face, GeomType, Plane, Solid, Vector, Wire

RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
V = Vector
X, Y, Z = V(1, 0, 0), V(0, 1, 0), V(0, 0, 1)


def params():
    """Módulo cad/mvp_params.py (P, derivadas)."""
    cad = os.path.join(RAIZ, "cad")
    if cad not in sys.path:
        sys.path.append(cad)                          # no fim: cad/b123d tem precedência
    import mvp_params
    return mvp_params


def poly_face(pts):
    """Face plana a partir de uma lista de pontos (x, y, z) ou Vector."""
    return Face(Wire.make_polygon([V(p) if isinstance(p, V) else V(*p) for p in pts], close=True))


def poly_arred(pts, raios):
    """Face no plano XY com os cantos arredondados. pts: (x, y); raios: um por ponto (0 = canto vivo)."""
    f = poly_face([(x, y, 0) for x, y in pts])
    for r in sorted({r for r in raios if r > 0}):
        alvo = [V(x, y, 0) for (x, y), q in zip(pts, raios) if q == r]
        f = f.fillet_2d(r, [v for v in f.vertices() if any((V(v.X, v.Y, 0) - a).length < 1e-6 for a in alvo)])
    return f


def extrude(face, vec):
    """Prisma: `face.extrude(vec)` do FreeCAD."""
    return Solid.extrude(face, V(vec))


def box(dx, dy, dz, p=(0, 0, 0)):
    """`Part.makeBox(dx, dy, dz, p)`: canto mínimo em p."""
    return Solid.make_box(dx, dy, dz, Plane(origin=V(p)))


def cyl(r, h, p=(0, 0, 0), dr=(0, 0, 1)):
    """`Part.makeCylinder(r, h, p, dr)`: base centrada em p, eixo dr."""
    return Solid.make_cylinder(r, h, Plane(origin=V(p), z_dir=V(dr)))


def cone(r1, r2, h, p=(0, 0, 0), dr=(0, 0, 1)):
    """`Part.makeCone(r1, r2, h, p, dr)`: r1 na base p, r2 em p + dr·h."""
    return Solid.make_cone(r1, r2, h, Plane(origin=V(p), z_dir=V(dr)))


def compound(shapes):
    """`Part.makeCompound(shapes)`."""
    return Compound(list(shapes))


def moved(shape, x, y, z):
    return shape.translate(V(x, y, z))


def rotated(shape, axis, deg, center=(0, 0, 0)):
    from build123d import Axis
    return shape.rotate(Axis(V(center), V(axis)), deg)


def placed(shape, origin, u, v, w):
    """Frame local -> mundo: X->u, Y->v, Z->w (base ortonormal destra), origem -> origin."""
    return shape.moved(Plane(origin=V(origin), x_dir=V(u), z_dir=V(w)).location)


def rounded_box(x0, x1, y0, y1, z0, z1, r, axis="Y"):
    """Caixa com as arestas paralelas a `axis` arredondadas (ferramenta de janela)."""
    b = box(x1 - x0, y1 - y0, z1 - z0, (x0, y0, z0))
    ax = dict(X=X, Y=Y, Z=Z)[axis]
    es = [e for e in b.edges() if abs(abs((e @ 1 - e @ 0).normalized().dot(ax)) - 1) < 1e-9]
    return b.fillet(r, es) if r > 0 else b


def _pontas(e):
    return e @ 0, e @ 1


def _mesma(shape, e):
    a, b = _pontas(e)
    for f in shape.edges():
        p, q = _pontas(f)
        if ((p - a).length < 1e-6 and (q - b).length < 1e-6) or ((p - b).length < 1e-6 and (q - a).length < 1e-6):
            return f
    raise ValueError("aresta não encontrada")


def round_edges(shape, axis, radius_fn, probe=0.2):
    """Arredonda as arestas retas paralelas a `axis` (perfil extrudado).

    radius_fn(ponto_médio, côncava) -> raio (0 = deixa viva); o ponto é Vector (.X/.Y/.Z).
    Agrupa por raio, do maior para o menor, e reconhece as arestas de novo a cada passo.
    Devolve (forma, pontos que não arredondaram)."""
    axis = V(axis).normalized()
    u = X if abs(axis.X) < 0.9 else Y
    u = (u - axis * u.dot(axis)).normalized()
    w = axis.cross(u)

    def dentro(shp, p):
        return any(s.is_inside(p, 1e-7) for s in shp.solids())

    def pick(shp):
        out = {}
        for e in shp.edges():
            if e.geom_type != GeomType.LINE:
                continue
            a, b = _pontas(e)
            d = b - a
            if d.length < 1e-6 or abs(abs(d.normalized().dot(axis)) - 1) > 1e-6:
                continue
            m = (a + b) * 0.5
            n = sum(dentro(shp, m + u * (su * probe) + w * (sw * probe)) for su in (-1, 1) for sw in (-1, 1))
            if n not in (1, 3):                        # plana/tangente
                continue
            r = radius_fn(m, n == 3)
            if r > 0:
                out.setdefault(round(r, 3), []).append(e)
        return out

    def filete(shp, r, es):
        novo = shp.fillet(r, es)
        if not novo.is_valid:
            raise ValueError("forma inválida")
        return novo

    failed, done = [], set()
    while True:
        groups = {r: es for r, es in pick(shape).items() if r not in done}
        if not groups:
            return shape, failed
        r = max(groups)
        done.add(r)
        try:
            shape = filete(shape, r, groups[r])
        except Exception:
            for e in groups[r]:                       # uma a uma: guarda as que falharem
                try:
                    shape = filete(shape, r, [_mesma(shape, e)])
                except Exception:
                    failed.append((r, e @ 0))


def _vizinhas(shape):
    """[(aresta, face, face)] das arestas com duas faces (casadas pelo meio e pelo comprimento)."""
    mapa = {}
    for f in shape.faces():
        for e in f.edges():
            m = e @ 0.5
            mapa.setdefault(tuple(round(v, 5) for v in (m.X, m.Y, m.Z, e.length)), []).append((e, f))
    return [(v[0][0], v[0][1], v[1][1]) for v in mapa.values() if len(v) == 2]


def chanfra(shape, tam_fn):
    """Chanfra as arestas convexas entre uma face horizontal e uma parede vertical.

    tam_fn(ponto_médio, normal da face horizontal) -> chanfro (0 = deixa viva). Devolve (forma, falhas)."""
    def grupos(shp):
        out = {}
        for e, f, g in _vizinhas(shp):
            m = e @ 0.5
            nf, ng = f.normal_at(m), g.normal_at(m)
            if abs(nf.Z) < abs(ng.Z):
                nf, ng = ng, nf
            if abs(nf.Z) < 0.9999 or abs(ng.Z) > 0.02:
                continue
            c = tam_fn(m, nf)
            if c <= 0:
                continue
            # convexa: andando para fora da parede, sai-se da face horizontal
            if any(s.is_inside(m + ng * 0.05 - nf * 0.05, 1e-6) or s.is_inside(m - ng * 0.05 + nf * 0.05, 1e-6)
                   for s in shp.solids()):
                continue
            out.setdefault((round(nf.Z), round(m.Z, 3), c), []).append(e)
        return out

    def tenta(shp, c, es):
        novo = shp.chamfer(c, None, es)
        limite = 1.5 * c * c * sum(e.length for e in es)
        if not novo.is_valid or len(novo.solids()) != 1 or not 0 < shp.volume - novo.volume < limite:
            raise ValueError("chanfro inválido")
        return novo.solids()[0]

    falhas = []
    for g in sorted(grupos(shape)):
        es = grupos(shape).get(g, [])
        try:
            shape = tenta(shape, g[2], es) if es else shape
        except Exception:                             # uma cadeia de arestas por vez
            for w in Wire.combine(es):
                try:
                    shape = tenta(shape, g[2], [_mesma(shape, e) for e in w.edges()])
                except Exception:
                    falhas.append((g, len(w.edges()), tuple(round(v, 1) for v in w.center())))
    return shape, falhas


def malha_fechada(shape):
    """True se a malha (a do STL) fecha: cada aresta em exatamente dois triângulos, volume igual ao do sólido."""
    v, t = shape.tessellate(0.02, 0.25)
    ids, novo = {}, []
    for p in v:
        novo.append(ids.setdefault((round(p.X, 5), round(p.Y, 5), round(p.Z, 5)), len(ids)))
    conta, vol = {}, 0.0
    for tri in t:
        a, b, c = (novo[i] for i in tri)
        if len({a, b, c}) < 3:
            continue
        p, q, r = (v[i] for i in tri)
        vol += p.dot(q.cross(r)) / 6
        for i, j in ((a, b), (b, c), (c, a)):
            conta[min(i, j), max(i, j)] = conta.get((min(i, j), max(i, j)), 0) + 1
    return all(n == 2 for n in conta.values()) and abs(vol - shape.volume) < 2e-3 * shape.volume
