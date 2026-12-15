"""Peças de fornecedor (STEP em cad/vendor/) catalogadas em cad/vendor/catalogo.toml.

    peca(id)          -> forma no referencial de montagem (cópia; cache BREP em .cache/biblioteca/)
    ponto(id, nome)   -> App.Vector de um ponto nomeado, no referencial de montagem
    entrada(id)       -> dict da entrada do catálogo
    buscar(texto="")  -> [(id, entrada)] com o texto no id, na descrição ou nas tags
    info(forma)       -> dict com caixa, volume, sólidos e furos/pinos cilíndricos
    parts()           -> todas as peças, para `make peca P=biblioteca`

Referencial de montagem: o STEP é movido para que `origem` (mm, coordenadas do STEP) vá para
(0, 0, 0) e depois girado por cada [eixo_x, eixo_y, eixo_z, graus] de `girar`, em ordem, em
torno da nova origem. Os `pontos` do catálogo já estão nesse referencial. Para cadastrar uma
peça, use `make lib-add F=arquivo.step ID=nome` e veja a skill biblioteca-pecas.
"""
import hashlib
import json
import os
import tomllib

import FreeCAD as App
import Part

V = App.Vector
VENDOR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "vendor")
CATALOGO = os.path.join(VENDOR, "catalogo.toml")
CACHE_DIR = os.path.join(os.path.dirname(os.path.dirname(VENDOR)), ".cache", "biblioteca")

_mem = {}


def catalogo():
    with open(CATALOGO, "rb") as f:
        return tomllib.load(f)


def entrada(id_):
    cat = catalogo()
    if id_ not in cat:
        raise KeyError(f"peça '{id_}' fora de {CATALOGO}; disponíveis: {', '.join(sorted(cat))}")
    return cat[id_]


def buscar(texto=""):
    t = texto.lower()
    out = []
    for id_, e in sorted(catalogo().items()):
        campos = [id_, e.get("descricao", ""), e.get("categoria", "")] + list(e.get("tags", []))
        if all(p in " ".join(campos).lower() for p in t.split()):
            out.append((id_, e))
    return out


def ler_step(caminho):
    s = Part.Shape()
    s.read(caminho)
    return s


def no_referencial(shape, e):
    """Aplica `origem` e `girar` da entrada `e` a uma cópia de `shape`."""
    s = shape.copy()
    o = e.get("origem", [0, 0, 0])
    s.translate(V(-o[0], -o[1], -o[2]))
    for ax, ay, az, deg in e.get("girar", []):
        s.rotate(V(0, 0, 0), V(ax, ay, az), deg)
    return s


def _chave(id_, e, caminho):
    h = hashlib.sha1()
    with open(caminho, "rb") as f:
        h.update(f.read())
    ref = {k: e.get(k) for k in ("origem", "girar")}
    h.update(json.dumps([ref, list(App.Version()[:3])], sort_keys=True).encode())
    return f"{id_}-{h.hexdigest()[:16]}.brep"


def peca(id_):
    """Forma da peça `id_` no referencial de montagem (sempre uma cópia nova)."""
    e = entrada(id_)
    caminho = os.path.join(VENDOR, e["arquivo"])
    if not os.path.isfile(caminho):
        raise FileNotFoundError(f"{id_}: arquivo {caminho} não existe")
    chave = _chave(id_, e, caminho)
    if chave not in _mem:
        brep = os.path.join(CACHE_DIR, chave)
        s = None
        if not os.environ.get("FC_NO_CACHE") and os.path.isfile(brep):
            s = Part.Shape()
            s.importBrep(brep)
        if s is None or s.isNull():
            s = no_referencial(ler_step(caminho), e)
            if not os.environ.get("FC_NO_CACHE"):
                os.makedirs(CACHE_DIR, exist_ok=True)
                s.exportBrep(brep)
        _mem[chave] = s
    return _mem[chave].copy()


def ponto(id_, nome):
    p = entrada(id_).get("pontos", {})
    if nome not in p:
        raise KeyError(f"{id_}: ponto '{nome}' não cadastrado; há {', '.join(sorted(p)) or 'nenhum'}")
    return V(*p[nome])


def info(shape):
    """Resumo para posicionar a peça: caixa, volume e cilindros agrupados por eixo e raio.

    Cada cilindro vem como (tipo, raio, ponto do eixo, direção, comprimento); `tipo` é 'furo'
    quando o eixo está fora do material (furo, rasgo) e 'pino' quando está dentro."""
    bb = shape.BoundBox
    grupos = {}
    for f in shape.Faces:
        su = f.Surface
        if su.TypeId != "Part::GeomCylinder":
            continue
        a = V(su.Axis).normalize()
        if (a.x, a.y, a.z) < (0, 0, 0):
            a = -a
        c = V(su.Center)
        c = c - a * c.dot(a)                                   # ponto do eixo mais perto da origem
        k = (round(su.Radius, 2),) + tuple(round(x, 2) + 0.0 for x in (a.x, a.y, a.z, c.x, c.y, c.z))
        fb = f.BoundBox
        lo, hi = [], []
        for x in (fb.XMin, fb.XMax):
            for y in (fb.YMin, fb.YMax):
                for z in (fb.ZMin, fb.ZMax):
                    lo.append(V(x, y, z).dot(a))
        t0, t1 = min(lo), max(lo)
        g = grupos.setdefault(k, dict(r=su.Radius, a=a, c=c, t0=t0, t1=t1))
        g["t0"], g["t1"] = min(g["t0"], t0), max(g["t1"], t1)
    cil = []
    for g in grupos.values():
        meio = g["c"] + g["a"] * ((g["t0"] + g["t1"]) / 2)
        tipo = "pino" if shape.isInside(meio, 1e-6, False) else "furo"
        cil.append((tipo, g["r"], meio, g["a"], g["t1"] - g["t0"]))
    cil.sort(key=lambda x: (-x[1], x[2].x, x[2].y, x[2].z))
    return dict(caixa=(bb.XMin, bb.YMin, bb.ZMin, bb.XMax, bb.YMax, bb.ZMax),
                volume=shape.Volume, solidos=len(shape.Solids), faces=len(shape.Faces),
                valida=shape.isValid() and not shape.isNull(), cilindros=cil)


def texto_info(d, max_cil=20):
    x0, y0, z0, x1, y1, z1 = d["caixa"]
    f = lambda v: f"{v:.2f}".replace("-0.00", "0.00")       # noqa: E731
    linhas = [f"  válida={d['valida']}  sólidos={d['solidos']}  faces={d['faces']}  vol={d['volume']:.1f} mm³",
              f"  caixa x {f(x0)}..{f(x1)}  y {f(y0)}..{f(y1)}  z {f(z0)}..{f(z1)}  "
              f"({x1 - x0:.2f} x {y1 - y0:.2f} x {z1 - z0:.2f})"]
    cil = d["cilindros"]
    if cil:
        linhas.append(f"  cilindros (maiores primeiro; {len(cil)} no total):")
    for tipo, r, p, a, comp in cil[:max_cil]:
        linhas.append(f"    {tipo:4s} Ø{2 * r:5.2f}  centro ({f(p.x)}, {f(p.y)}, {f(p.z)})  "
                      f"eixo ({f(a.x)}, {f(a.y)}, {f(a.z)})  comp {comp:.2f}")
    if len(cil) > max_cil:
        linhas.append(f"    ... mais {len(cil) - max_cil}")
    return "\n".join(linhas)


def parts(d=None):
    return [(id_, peca(id_), "black") for id_ in sorted(catalogo())]

