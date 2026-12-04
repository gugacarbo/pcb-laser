"""Cache em disco de operações geométricas lentas (BREP em .cache/geometria/, na raiz do repo).

A chave junta:
  * a impressão digital da forma de entrada (vértices, volume, área, centro de massa);
  * os argumentos simples (números, vetores, tuplas, dicts);
  * as funções passadas como argumento (ex.: radius_fn do round_edges): bytecode,
    constantes, valores capturados (closure) e globais que elas leem (ex.: o dict P);
  * o bytecode da própria função cacheada e a versão do FreeCAD.

Se algum valor não tiver uma representação estável (objeto sem repr útil), a chamada
roda sem cache: nunca devolve forma velha. FC_NO_CACHE=1 desliga tudo.
Para limpar: apague .cache/geometria/ (ou `make limpar`).
"""
import functools
import hashlib
import json
import os
import types

import FreeCAD as App
import Part

CACHE_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
                         ".cache", "geometria")
STATS = dict(hit=0, miss=0, skip=0)


class _Unstable(Exception):
    pass


def shape_sig(shape):
    r = lambda x: round(x, 4) + 0.0                              # noqa: E731
    verts = sorted((r(v.X), r(v.Y), r(v.Z)) for v in shape.Vertexes)
    bb = shape.BoundBox
    sig = dict(v=verts, n=(len(shape.Solids), len(shape.Faces), len(shape.Edges)),
               vol=round(shape.Volume, 3), area=round(shape.Area, 3),
               bb=[r(bb.XMin), r(bb.YMin), r(bb.ZMin), r(bb.XMax), r(bb.YMax), r(bb.ZMax)])
    sig["cm"] = [(r(c.x), r(c.y), r(c.z)) for c in (x.CenterOfMass for x in shape.Solids)]
    return hashlib.sha1(json.dumps(sig, sort_keys=True).encode()).hexdigest()


def _code_sig(code, h):
    h.update(code.co_code)
    h.update(repr(code.co_names).encode())
    for c in code.co_consts:
        if isinstance(c, types.CodeType):
            _code_sig(c, h)
        else:
            h.update(repr(c).encode())


def _sig(x, h, depth=0, seen=None):
    """Acrescenta x ao hash h; levanta _Unstable se não der para representar de forma estável."""
    seen = set() if seen is None else seen
    if depth > 8:
        raise _Unstable("profundo demais")
    if x is None or isinstance(x, (bool, int, str)):
        h.update(repr(x).encode())
    elif isinstance(x, float):
        h.update(repr(round(x, 9)).encode())
    elif isinstance(x, App.Vector):
        h.update(repr((round(x.x, 9), round(x.y, 9), round(x.z, 9))).encode())
    elif isinstance(x, Part.Shape):
        h.update(shape_sig(x).encode())
    elif isinstance(x, (list, tuple)):
        h.update(b"[")
        for i in x:
            _sig(i, h, depth + 1, seen)
        h.update(b"]")
    elif isinstance(x, dict):
        h.update(b"{")
        for k in sorted(x, key=repr):
            h.update(repr(k).encode())
            _sig(x[k], h, depth + 1, seen)
        h.update(b"}")
    elif isinstance(x, types.FunctionType):
        if id(x) in seen:
            h.update(b"<rec>")
            return
        seen.add(id(x))
        _code_sig(x.__code__, h)
        for d in (x.__defaults__ or ()):
            _sig(d, h, depth + 1, seen)
        for cell in (x.__closure__ or ()):
            try:
                v = cell.cell_contents
            except ValueError:                       # célula ainda vazia
                v = None
            _sig(v, h, depth + 1, seen)
        g = x.__globals__
        for name in x.__code__.co_names:              # globais lidos pela função (P, constantes...)
            v = g.get(name)
            if v is None or isinstance(v, (types.ModuleType, type)):
                continue
            if isinstance(v, types.BuiltinFunctionType):
                continue
            h.update(name.encode())
            _sig(v, h, depth + 1, seen)
    else:
        raise _Unstable(type(x).__name__)


def _key(fn, args, kwargs):
    h = hashlib.sha1()
    h.update(repr(App.Version()[:3]).encode())
    _code_sig(fn.__code__, h)
    _sig(list(args), h)
    _sig(kwargs, h)
    return h.hexdigest()


def _dump(obj, base):
    """Serializa o resultado: formas viram .brep, o resto vai num JSON."""
    shapes = []

    def enc(o):
        if isinstance(o, Part.Shape):
            shapes.append(o)
            return {"__shape__": len(shapes) - 1}
        if isinstance(o, App.Vector):
            return {"__vec__": [o.x, o.y, o.z]}
        if isinstance(o, (list, tuple)):
            return {"__seq__": [enc(i) for i in o], "t": isinstance(o, tuple)}
        if o is None or isinstance(o, (bool, int, float, str)):
            return o
        raise _Unstable(type(o).__name__)

    data = enc(obj)
    for i, s in enumerate(shapes):
        s.exportBrep(f"{base}.{i}.brep")
    tmp = base + ".json.tmp"
    with open(tmp, "w") as f:
        json.dump(data, f)
    os.replace(tmp, base + ".json")


def _load(base):
    with open(base + ".json") as f:
        data = json.load(f)

    def dec(o):
        if isinstance(o, dict):
            if "__shape__" in o:
                s = Part.Shape()
                s.read(f"{base}.{o['__shape__']}.brep")
                return s
            if "__vec__" in o:
                return App.Vector(*o["__vec__"])
            seq = [dec(i) for i in o["__seq__"]]
            return tuple(seq) if o["t"] else seq
        return o

    return dec(data)


def disk_cached(fn):
    """Decorador: guarda o resultado de fn em .cache/geometria/<fn>/<chave>.*"""
    @functools.wraps(fn)
    def wrapper(*args, **kwargs):
        if os.environ.get("FC_NO_CACHE") == "1":
            return fn(*args, **kwargs)
        try:
            k = _key(fn, args, kwargs)
        except _Unstable:
            STATS["skip"] += 1
            return fn(*args, **kwargs)
        d = os.path.join(CACHE_DIR, fn.__name__)
        base = os.path.join(d, k)
        if os.path.exists(base + ".json"):
            try:
                out = _load(base)
                STATS["hit"] += 1
                return out
            except Exception:
                pass                                  # arquivo corrompido: recalcula
        out = fn(*args, **kwargs)
        STATS["miss"] += 1
        try:
            os.makedirs(d, exist_ok=True)
            _dump(out, base)
        except Exception:
            pass
        return out
    return wrapper
