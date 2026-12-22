"""Ponte build123d -> FreeCAD: as peças de cad/b123d/ usadas como módulos dentro do FreeCAD.

    from ponte import modulo
    linear_motion = modulo("linear_motion")
    forma = linear_motion.t8_flange_nut()        # Part.Shape; Vector vira App.Vector
    fasteners.DIN125[3.0]["t"]                   # constantes também

O FreeCAD não tem build123d no Python dele, então as chamadas vão para um processo do ambiente
do `uv` (cad/b123d/servidor.py) e as formas voltam em BREP (geometria exata, sem malha). Cada
resposta fica em .cache/ponte/, com chave pelo conteúdo do módulo e do que ele importa; com tudo
em cache o processo nem é aberto. FC_NO_CACHE=1 ignora o cache.

Dentro do próprio ambiente build123d, `modulo()` devolve o módulo real.
"""
import ast
import hashlib
import importlib
import json
import os
import subprocess
import sys

_CAD = os.path.dirname(os.path.abspath(__file__))
_RAIZ = os.path.dirname(_CAD)
_B123D = os.path.join(_CAD, "b123d")
CACHE = os.path.join(_RAIZ, ".cache", "ponte")
STATS = dict(hit=0, miss=0)

_servidor = None                                      # (processo, assinatura das fontes)


def _bytes(caminho):
    with open(caminho, "rb") as f:
        return f.read()


def _dependencias(nome, vistos=None):
    """Arquivos de cad/b123d/ de que o módulo depende (ele, _comum e os imports, em cadeia)."""
    vistos = {} if vistos is None else vistos
    caminho = os.path.join(_B123D, nome + ".py")
    if nome in vistos or not os.path.isfile(caminho):
        return vistos
    vistos[nome] = caminho
    for n in ast.walk(ast.parse(_bytes(caminho))):
        nomes = [a.name for a in n.names] if isinstance(n, ast.Import) else [n.module] if isinstance(n, ast.ImportFrom) else []
        for m in nomes:
            _dependencias(m or "", vistos)
    return vistos


def _assinatura(nome):
    deps = _dependencias(nome)
    if not deps:
        raise ImportError(f"peça build123d não encontrada: cad/b123d/{nome}.py")
    arqs = sorted(deps.values()) + [os.path.join(_B123D, "servidor.py"), os.path.join(_RAIZ, "uv.lock")]
    if any(n != "_comum" and b"params()" in _bytes(a) for n, a in deps.items()):   # parts() lê P e derivadas()
        arqs += [os.path.join(_CAD, "mvp_params.py")] + sorted(_dependencias("lsu_brother").values())
    if "biblioteca" in deps:
        vendor = os.path.join(_CAD, "vendor")
        arqs += sorted(os.path.join(vendor, a) for a in os.listdir(vendor))
    h = hashlib.sha1()
    for a in arqs:
        if os.path.isfile(a):
            h.update(os.path.basename(a).encode() + b"\0" + hashlib.sha1(_bytes(a)).digest())
    return h.hexdigest()


def _python():
    for p in (os.path.join(_RAIZ, ".venv", "bin", "python"), os.path.join(_RAIZ, ".venv", "Scripts", "python.exe")):
        if os.path.isfile(p):
            return p
    raise RuntimeError("ambiente build123d ausente: rode `uv sync` na raiz do repositório")


def encerrar():
    """Fecha o processo build123d (reabre sozinho na próxima chamada)."""
    global _servidor
    if _servidor:
        p = _servidor[0]
        _servidor = None
        p.stdin.close()
        p.wait(timeout=10)
        p.stdout.close()


def _pedir(pedido, assinatura):
    global _servidor
    if _servidor and (assinatura != _servidor[1].setdefault(pedido["mod"], assinatura) or _servidor[0].poll() is not None):
        encerrar()                                    # fonte editada: reabre para reimportar
    if not _servidor:
        # o AppImage do FreeCAD exporta bibliotecas e PYTHONHOME dele: não podem vazar para o venv
        env = {k: v for k, v in os.environ.items()
               if k not in ("LD_LIBRARY_PATH", "LD_PRELOAD") and not k.startswith("PYTHON")}
        os.makedirs(CACHE, exist_ok=True)
        with open(os.path.join(CACHE, "servidor.log"), "w") as log:
            p = subprocess.Popen([_python(), os.path.join(_B123D, "servidor.py")], env=env, cwd=_RAIZ, text=True,
                                 encoding="utf-8", stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=log)
        _servidor = (p, {pedido["mod"]: assinatura})
    p = _servidor[0]
    try:
        p.stdin.write(json.dumps(pedido) + "\n")
        p.stdin.flush()
        linha = p.stdout.readline()
    except BrokenPipeError:
        linha = ""
    if not linha:
        _servidor = None
        raise RuntimeError("o processo build123d caiu; veja " + os.path.join(CACHE, "servidor.log"))
    r = json.loads(linha)
    if "erro" in r:
        raise RuntimeError(f"build123d, {pedido['mod']}.{pedido['nome']}: {r['erro']}")
    return r


def _codificar(x):
    """Argumentos: números, textos, listas, tuplas, dicts e App.Vector."""
    import FreeCAD as App
    if x is None or isinstance(x, (bool, int, float, str)):
        return x
    if isinstance(x, App.Vector):
        return {"V": [x.x, x.y, x.z]}
    if isinstance(x, tuple):
        return {"T": [_codificar(i) for i in x]}
    if isinstance(x, list):
        return [_codificar(i) for i in x]
    if isinstance(x, dict):
        return {"D": [[_codificar(k), _codificar(v)] for k, v in x.items()]}
    raise TypeError(f"ponte: argumento não suportado: {type(x).__name__}")


def _decodificar(x):
    import FreeCAD as App
    import Part
    if isinstance(x, list):
        return [_decodificar(i) for i in x]
    if not isinstance(x, dict):
        return x
    (t, v), = x.items()
    if t == "V":
        return App.Vector(*v)
    if t == "T":
        return tuple(_decodificar(i) for i in v)
    if t == "D":
        return {_decodificar(k): _decodificar(i) for k, i in v}
    s = Part.Shape()
    s.importBrep(os.path.join(CACHE, v))
    return s


def _resolver(mod, nome, args=None, kwargs=None):
    """args None: lê o atributo; senão chama a função."""
    pedido = dict(mod=mod, nome=nome, args=None if args is None else _codificar(list(args)),
                  kwargs=_codificar(kwargs or {}))
    ass = _assinatura(mod)
    chave = hashlib.sha1((ass + json.dumps(pedido, sort_keys=True)).encode()).hexdigest()
    arq = os.path.join(CACHE, chave + ".json")
    r = None
    if not os.environ.get("FC_NO_CACHE") and os.path.isfile(arq):
        with open(arq, encoding="utf-8") as f:
            r = json.load(f)
        STATS["hit"] += 1
    if r is None:
        STATS["miss"] += 1
        r = _pedir(dict(pedido, chave=chave, pasta=CACHE), ass)
        tmp = f"{arq}.{os.getpid()}.tmp"              # o .json entra por último: cache nunca fica pela metade
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(r, f)
        os.replace(tmp, arq)
    if r["saida"]:
        print(r["saida"], end="")                     # avisos da peça, também quando vem do cache
    return r


class _Modulo:
    def __init__(self, nome):
        self.__name__ = nome

    def __getattr__(self, nome):
        if nome.startswith("__"):
            raise AttributeError(nome)
        r = _resolver(self.__name__, nome)
        if r.get("falta"):
            raise AttributeError(f"cad/b123d/{self.__name__}.py não tem {nome}")
        if r.get("funcao"):
            def valor(*args, **kwargs):
                return _decodificar(_resolver(self.__name__, nome, args, kwargs)["valor"])
            valor.__name__ = nome
        else:
            valor = _decodificar(r["valor"])
        setattr(self, nome, valor)
        return valor


def modulo(nome):
    if "_comum" in sys.modules:                       # já estamos no ambiente build123d
        return importlib.import_module(nome)
    _assinatura(nome)                                 # erro cedo se a peça não existir
    return _Modulo(nome)
