"""Peças de fornecedor (STEP em cad/vendor/) catalogadas em cad/vendor/catalogo.toml.

    peca(id)          -> forma no referencial de montagem (cópia; cache em memória)
    ponto(id, nome)   -> Vector de um ponto nomeado, no referencial de montagem
    entrada(id)       -> dict da entrada do catálogo
    buscar(texto="")  -> [(id, entrada)] com o texto no id, na descrição ou nas tags
    info(forma)       -> dict com caixa, volume, sólidos e furos/pinos cilíndricos
    parts()           -> todas as peças, para `make peca P=biblioteca`

Referencial de montagem: o STEP é movido para que `origem` (mm, coordenadas do STEP) vá para
(0, 0, 0) e depois girado por cada [eixo_x, eixo_y, eixo_z, graus] de `girar`, em ordem, em
torno da nova origem. Os `pontos` do catálogo já estão nesse referencial. Para cadastrar uma
peça, use `make lib-add F=arquivo.step ID=nome` e veja a skill biblioteca-pecas.

Porta build123d de cad/parts/biblioteca.py (sem cache em disco: só em memória, por processo).
"""
import copy
import functools
import json
import os
import tomllib

from build123d import Compound, GeomType
from OCP.BRepAdaptor import BRepAdaptor_Surface
from OCP.BRepClass3d import BRepClass3d_SolidClassifier
from OCP.IFSelect import IFSelect_RetDone
from OCP.STEPControl import STEPControl_Reader
from OCP.TopAbs import TopAbs_IN

from _comum import RAIZ, V, rotated

VENDOR = os.path.join(RAIZ, "cad", "vendor")
CATALOGO = os.path.join(VENDOR, "catalogo.toml")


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
    leitor = STEPControl_Reader()
    if leitor.ReadFile(caminho) != IFSelect_RetDone:
        raise OSError(f"não foi possível ler o STEP {caminho}")
    leitor.TransferRoots()
    return Compound.cast(leitor.OneShape())


def no_referencial(shape, e):
    """Aplica `origem` e `girar` da entrada `e` a uma cópia de `shape`."""
    o = e.get("origem", [0, 0, 0])
    s = shape.translate(V(-o[0], -o[1], -o[2]))
    for ax, ay, az, deg in e.get("girar", []):
        s = rotated(s, (ax, ay, az), deg)
    return s


@functools.lru_cache(maxsize=None)
def _carregar(caminho, modificado, ref):
    """STEP lido e posto no referencial; a chave muda se o arquivo ou `origem`/`girar` mudarem."""
    return no_referencial(ler_step(caminho), json.loads(ref))


def peca(id_):
    """Forma da peça `id_` no referencial de montagem (sempre uma cópia nova)."""
    e = entrada(id_)
    caminho = os.path.join(VENDOR, e["arquivo"])
    if not os.path.isfile(caminho):
        raise FileNotFoundError(f"{id_}: arquivo {caminho} não existe")
    ref = {k: e[k] for k in ("origem", "girar") if k in e}
    return copy.deepcopy(_carregar(caminho, os.stat(caminho).st_mtime_ns, json.dumps(ref, sort_keys=True)))


def ponto(id_, nome):
    p = entrada(id_).get("pontos", {})
    if nome not in p:
        raise KeyError(f"{id_}: ponto '{nome}' não cadastrado; há {', '.join(sorted(p)) or 'nenhum'}")
    return V(*p[nome])


def _dentro(shape, p, tol):
    """`Shape.isInside(p, tol, False)`: estritamente dentro (sobre uma face não conta)."""
    c = BRepClass3d_SolidClassifier(shape.wrapped)
    c.Perform(p.to_pnt(), tol)
    return c.State() == TopAbs_IN


def info(shape):
    """Resumo para posicionar a peça: caixa, volume e cilindros agrupados por eixo e raio.

    Cada cilindro vem como (tipo, raio, ponto do eixo, direção, comprimento); `tipo` é 'furo'
    quando o eixo está fora do material (furo, rasgo) e 'pino' quando está dentro."""
    bb = shape.bounding_box()
    grupos = {}
    for f in shape.faces():
        if f.geom_type != GeomType.CYLINDER:
            continue
        su = BRepAdaptor_Surface(f.wrapped).Cylinder()
        a = V(su.Axis().Direction()).normalized()
        if (a.X, a.Y, a.Z) < (0, 0, 0):
            a = -a
        c = V(su.Location())
        c = c - a * c.dot(a)                                   # ponto do eixo mais perto da origem
        k = (round(su.Radius(), 2),) + tuple(round(x, 2) + 0.0 for x in (a.X, a.Y, a.Z, c.X, c.Y, c.Z))
        fb = f.bounding_box()
        lo = []
        for x in (fb.min.X, fb.max.X):
            for y in (fb.min.Y, fb.max.Y):
                for z in (fb.min.Z, fb.max.Z):
                    lo.append(V(x, y, z).dot(a))
        t0, t1 = min(lo), max(lo)
        g = grupos.setdefault(k, dict(r=su.Radius(), a=a, c=c, t0=t0, t1=t1))
        g["t0"], g["t1"] = min(g["t0"], t0), max(g["t1"], t1)
    cil = []
    for g in grupos.values():
        meio = g["c"] + g["a"] * ((g["t0"] + g["t1"]) / 2)
        tipo = "pino" if _dentro(shape, meio, 1e-6) else "furo"
        cil.append((tipo, g["r"], meio, g["a"], g["t1"] - g["t0"]))
    cil.sort(key=lambda x: (-x[1], x[2].X, x[2].Y, x[2].Z))
    return dict(caixa=(bb.min.X, bb.min.Y, bb.min.Z, bb.max.X, bb.max.Y, bb.max.Z),
                volume=shape.volume, solidos=len(shape.solids()), faces=len(shape.faces()),
                valida=bool(shape.is_valid and not shape.wrapped.IsNull()), cilindros=cil)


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
        linhas.append(f"    {tipo:4s} Ø{2 * r:5.2f}  centro ({f(p.X)}, {f(p.Y)}, {f(p.Z)})  "
                      f"eixo ({f(a.X)}, {f(a.Y)}, {f(a.Z)})  comp {comp:.2f}")
    if len(cil) > max_cil:
        linhas.append(f"    ... mais {len(cil) - max_cil}")
    return "\n".join(linhas)


def parts(d=None):
    return [(id_, peca(id_), "black") for id_ in sorted(catalogo())]
