"""Espessura de parede de peças impressas, por raios (como os analisadores de impressão 3D).

A peça é malhada (malha comum, que segue a geometria) e a superfície é amostrada com pontos
a cada ~`step` mm. De cada ponto sai um raio para dentro do material (contra a normal); a
espessura local é a distância até o raio sair do outro lado, se a face de saída estiver de
frente para a de entrada (normais a mais de 120°): perto de uma quina comum o raio sai pela face
do lado, e isso não é parede fina. Parede fina entre um furo e a
borda aparece do mesmo jeito: o raio sai da parede do furo e cruza a parede até a face de
fora. Só interessa parede fina, então cada raio só é testado contra os triângulos a menos de
`reach` mm (grade espacial): o custo cresce com a área da peça, não com o quadrado.

    from wall_thickness import thin_walls
    rep = thin_walls(shape, limit=1.2)

Para não refazer peças que não mudaram, `thin_walls_cached` guarda o resultado num JSON, com a
chave = hash da geometria (vértices, volume, área) + parâmetros + versão do algoritmo (`VERSION`; mude
quando o cálculo mudar, para invalidar o cache).

Limites usuais (bico 0,4): < 0,8 mm não sai (menos de 2 perímetros); < 1,2 mm sai frágil.
Bem junto de uma aresta viva a leitura pode cair (o raio sai pelo canto); por isso o mínimo
só vale se a mancha fina tiver pelo menos `min_area` mm².
"""
import hashlib
import json
import os

import numpy as np

VERSION = 3
FACING = 0.5      # cos(60°): a face de saída tem de estar de frente (normais a > 120°)


def _mesh(shape, defl=0.02):
    import MeshPart
    m = MeshPart.meshFromShape(Shape=shape, LinearDeflection=defl, AngularDeflection=0.25,
                               Relative=False)
    pts = np.array([[p.x, p.y, p.z] for p in m.Points])
    tri = np.array([f.PointIndices for f in m.Facets], dtype=int)
    return pts[tri]                                          # (T, 3 vértices, xyz)


def _samples(V, nrm, area, step):
    """Pontos espalhados em cada triângulo (grade baricêntrica), com normal e área de cada um."""
    P, N, A = [], [], []
    edge = np.max(np.linalg.norm(V - np.roll(V, 1, axis=1), axis=2), axis=1)
    ks = np.clip(np.ceil(edge / step).astype(int), 1, 60)
    for k in np.unique(ks):
        idx = np.where(ks == k)[0]
        bary = np.array([((i + 1 / 3) / k, (j + 1 / 3) / k) for i in range(k) for j in range(k - i)])
        bary = np.vstack([bary, np.array([((i + 2 / 3) / k, (j + 2 / 3) / k)
                                          for i in range(k - 1) for j in range(k - 1 - i)]).reshape(-1, 2)])
        v0, e1, e2 = V[idx, 0], V[idx, 1] - V[idx, 0], V[idx, 2] - V[idx, 0]
        pts = v0[:, None] + bary[None, :, :1] * e1[:, None] + bary[None, :, 1:] * e2[:, None]
        P.append(pts.reshape(-1, 3))
        N.append(np.repeat(nrm[idx], len(bary), axis=0))
        A.append(np.repeat(area[idx] / len(bary), len(bary)))
    return np.vstack(P), np.vstack(N), np.concatenate(A)


def ray_thickness(shape, step=0.7, reach=3.0, defl=0.02, normals=False):
    """Espessura (até `reach`; acima disso dá inf) em pontos da superfície: (pontos, espessuras,
    áreas) e, com `normals`, também as normais para fora de cada ponto."""
    V = _mesh(shape, defl)
    v0, e1, e2 = V[:, 0], V[:, 1] - V[:, 0], V[:, 2] - V[:, 0]
    nrm = np.cross(e1, e2)
    area = np.linalg.norm(nrm, axis=1) / 2
    keep = area > 1e-9
    V, v0, e1, e2, nrm, area = V[keep], v0[keep], e1[keep], e2[keep], nrm[keep], area[keep]
    nrm /= (2 * area)[:, None]
    if np.einsum("ij,ij->", v0, nrm * (2 * area)[:, None]) < 0:      # normais para fora
        nrm = -nrm
    P, N, A = _samples(V, nrm, area, step)
    D = -N                                                   # para dentro do material
    O = P + D * 1e-4
    th = np.full(len(P), np.inf)
    # grade: célula de lado `reach`; cada triângulo entra nas células que sua caixa (+reach) toca
    cell = reach
    lo = V.min(axis=1) - reach
    hi = V.max(axis=1) + reach
    c_lo = np.floor(lo / cell).astype(int)
    c_hi = np.floor(hi / cell).astype(int)
    buckets = {}
    for t in range(len(V)):
        for i in range(c_lo[t, 0], c_hi[t, 0] + 1):
            for j in range(c_lo[t, 1], c_hi[t, 1] + 1):
                for k in range(c_lo[t, 2], c_hi[t, 2] + 1):
                    buckets.setdefault((i, j, k), []).append(t)
    pc = np.floor(P / cell).astype(int)
    keys, inv = np.unique(pc, axis=0, return_inverse=True)
    inv = inv.ravel()
    for ci, key in enumerate(map(tuple, keys)):
        tris = buckets.get(key)
        if not tris:
            continue
        tris = np.array(tris)
        rays = np.where(inv == ci)[0]
        a0, a1, a2, an = v0[tris], e1[tris], e2[tris], nrm[tris]
        for s in range(0, len(rays), 512):
            r = rays[s:s + 512]
            o, d = O[r], D[r]
            p = np.cross(d[:, None, :], a2[None])            # Möller-Trumbore
            det = np.einsum("tk,rtk->rt", a1, p)
            good = np.abs(det) > 1e-12
            invd = np.where(good, 1.0 / np.where(good, det, 1.0), 0.0)
            tv = o[:, None, :] - a0[None]
            u = np.einsum("rtk,rtk->rt", tv, p) * invd
            q = np.cross(tv, a1[None])
            v = np.einsum("rk,rtk->rt", d, q) * invd
            t = np.einsum("tk,rtk->rt", a2, q) * invd
            dn = np.einsum("rk,tk->rt", d, an)
            hit = good & (u >= -1e-9) & (v >= -1e-9) & (u + v <= 1 + 1e-9) & (t > 1e-3) & (t <= reach) & (dn > 1e-6)
            tt = np.where(hit, t, np.inf)
            j = tt.argmin(axis=1)                            # primeira saída do material
            i = np.arange(len(r))
            # só é parede se a face de saída estiver de frente para a de entrada; saída de lado
            # (quina comum, < 90°) é borda, não parede fina
            th[r] = np.where(dn[i, j] > FACING, tt[i, j], np.inf)
    return (P, th, A, N) if normals else (P, th, A)


def thin_walls(shape, limit=1.2, step=0.7, reach=3.0, min_area=0.5):
    """Resumo: espessura mínima (de uma mancha de pelo menos `min_area` mm²), onde ela fica (`at`,
    na superfície, e `to`, do outro lado da parede) e área da superfície com parede abaixo de
    `limit`."""
    P, th, A, N = ray_thickness(shape, step, reach, normals=True)
    fin = np.isfinite(th)
    order = np.argsort(np.where(fin, th, np.inf))
    acc, tmin, at, to = 0.0, None, None, None
    for i in order:
        if not fin[i]:
            break
        acc += A[i]
        if acc >= min_area:
            tmin, at, to = float(th[i]), P[i], P[i] - N[i] * th[i]   # entrada e saída do raio
            break
    thin = fin & (th < limit)
    return dict(min=tmin, at=at, to=to, thin_area=float(A[thin].sum()), n=int(len(th)))


def shape_key(shape, **params):
    """Impressão digital da geometria (não do BREP: a mesma peça lida do arquivo e recém-gerada
    na memória dá BREPs diferentes). Vértices arredondados a 1 µm, volume, área, centro de massa
    e contagem de faces/arestas, mais os parâmetros do cálculo e a versão."""
    r = lambda x: round(x, 3) + 0.0                          # noqa: E731  (+0.0: -0.0 vira 0.0)
    verts = sorted((r(v.X), r(v.Y), r(v.Z)) for v in shape.Vertexes)
    cm = shape.CenterOfMass if hasattr(shape, "CenterOfMass") else shape.BoundBox.Center
    sig = dict(v=verts, n=(len(shape.Faces), len(shape.Edges)), vol=round(shape.Volume, 2),
               area=round(shape.Area, 2), cm=(r(cm.x), r(cm.y), r(cm.z)))
    h = hashlib.sha1(json.dumps(sig, sort_keys=True).encode())
    h.update(json.dumps(dict(params, v=VERSION), sort_keys=True).encode())
    return h.hexdigest()


def load_cache(path):
    try:
        with open(path) as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def save_cache(path, cache):
    tmp = path + ".tmp"
    with open(tmp, "w") as f:
        json.dump(cache, f)
    os.replace(tmp, path)


def thin_walls_cached(shape, cache, limit=1.2, step=0.7, reach=3.0, min_area=0.5):
    """Igual a thin_walls, mas usa/atualiza `cache` (dict). Retorna (resultado, chave, veio_do_cache)."""
    k = shape_key(shape, limit=limit, step=step, reach=reach, min_area=min_area)
    if k in cache:
        return cache[k], k, True
    r = thin_walls(shape, limit, step, reach, min_area)
    for key in ("at", "to"):
        r[key] = None if r[key] is None else [float(c) for c in r[key]]
    cache[k] = r
    return r, k, False
