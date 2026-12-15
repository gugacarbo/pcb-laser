"""Extrai UM grupo da montagem (build/mvp.FCStd) para build/grupos/<grupo>.FCStd.

    make grupo G=base            # só a base
    make grupo G=mesa CTX=1      # a mesa + o resto da máquina transparente (contexto)
    make grupo G=mesa/carro      # um subgrupo (mesa/mesa, mesa/carro, mesa/porca, mesa/guias,
                                 #   mesa/acionamento, mesa/fimcurso); CTX=1 mostra o resto
    make grupo G=mesa CTX=base   # contexto só da base (CTX=base,fixacoes etc.)
    make grupos                  # todos

Grupos (pastas do gen_mvp.py):
    base      G_Frame  longarinas, cabeceiras, pastilhas
    mesa      G_Stage  varões, LM8LUU e blocos, mesa, placa, fuso, motor, micro chave
    lsu       G_LSU    LSU Brother, diodo, colunas, chapa, pilares, monitor, medidor de foco
    fixacoes  G_Fix    M5 + porcas T + arruelas das longarinas

As cores vão nas propriedades Cor/Transparencia; na GUI, abra com cad/tools/cores.py
(abrir("base")) para vê-las. Imprime uma linha por peça (volume e caixa) para conferência.
"""
import os

import FreeCAD as App

def _pcb_raiz():
    """Raiz do repo: $PCB_ROOT; senão sobe de __file__ (na GUI, defina-o antes do exec) ou da pasta atual."""
    for d in (os.environ.get("PCB_ROOT"),
              os.path.dirname(os.path.abspath(globals()["__file__"])) if "__file__" in globals() else None,
              os.getcwd()):
        while d:
            if os.path.isfile(os.path.join(d, "AGENTS.md")) and os.path.isdir(os.path.join(d, "cad")):
                return d
            d = None if os.path.dirname(d) == d else os.path.dirname(d)
    raise RuntimeError("raiz do pcb-laser não encontrada: defina PCB_ROOT ou __file__ antes do exec")


ROOT = _pcb_raiz()
GRUPOS = dict(base="G_Frame", mesa="G_Stage", lsu="G_LSU", fixacoes="G_Fix")
SUBPREFIXO = dict(mesa="G_Y_")              # mesa/carro -> objeto G_Y_carro (Y_SUBGRUPOS no gen_mvp.py)


def _resolve(src, nome):
    """'base' -> G_Frame; 'mesa/carro' -> G_Y_carro. Devolve o objeto ou None."""
    if "/" not in nome:
        return src.getObject(GRUPOS[nome]) if nome in GRUPOS else None
    pai, sub = nome.split("/", 1)
    return src.getObject(SUBPREFIXO.get(pai, "") + sub) if pai in SUBPREFIXO else None


def _subgrupos(src):
    return [f"{p}/{o.Name[len(pre):]}" for p, pre in SUBPREFIXO.items()
            for o in src.Objects if o.Name.startswith(pre)]
SRC = os.path.join(os.environ.get("PCB_OUT") or os.path.join(ROOT, "build"), "mvp.FCStd")
OUT_DIR = os.path.join(ROOT, "build", "grupos")


def _membros(grp):
    """Part::Feature dentro do grupo, recursivo (subgrupos e App::Part)."""
    out = []
    for o in getattr(grp, "Group", []):
        if o.TypeId == "Part::Feature":
            out.append(o)
        elif hasattr(o, "Group"):
            out += _membros(o)
    return out


def _copia(dst, o, grp, transp=None, prefixo=""):
    n = dst.addObject("Part::Feature", prefixo + o.Name)
    s = o.Shape.copy()
    s.Placement = o.getGlobalPlacement()                # Mesa_Movel: posição no mundo
    n.Shape = s
    n.Label = prefixo + o.Label
    for prop, tipo in (("Cor", "App::PropertyColor"), ("Transparencia", "App::PropertyInteger"),
                       ("Oculto", "App::PropertyBool")):
        if hasattr(o, prop):
            n.addProperty(tipo, prop, "Visual")
            setattr(n, prop, getattr(o, prop))
    if transp is not None:
        if not hasattr(n, "Transparencia"):
            n.addProperty("App::PropertyInteger", "Transparencia", "Visual")
        n.Transparencia = max(transp, n.Transparencia)
    grp.addObject(n)
    return n


def _arvore(dst, src_grp, dst_grp):
    """Copia as peças mantendo as subpastas (a Mesa_Movel vira pasta: as formas já estão no lugar)."""
    for o in getattr(src_grp, "Group", []):
        if o.TypeId == "Part::Feature":
            _copia(dst, o, dst_grp)
        elif hasattr(o, "Group"):
            sub = dst.addObject("App::DocumentObjectGroup", o.Name)
            sub.Label = o.Label
            dst_grp.addObject(sub)
            _arvore(dst, o, sub)


def extrair(nome, contexto=False):
    src = App.openDocument(SRC)
    try:
        grp = _resolve(src, nome)
        if grp is None:
            print(f"grupo desconhecido: {nome} (use {', '.join(list(GRUPOS) + _subgrupos(src))})")
            print("RESULTADO: FALHOU")
            return
        alvo = _membros(grp)
        arq = nome.replace("/", "_")
        dst = App.newDocument("grupo_" + arq)
        g = dst.addObject("App::DocumentObjectGroup", "G_" + arq)
        g.Label = f"{nome} (de build/mvp.FCStd)"
        _arvore(dst, grp, g)
        if contexto:
            nomes = {o.Name for o in alvo}
            gc = dst.addObject("App::DocumentObjectGroup", "G_contexto")
            gc.Label = "contexto (resto da máquina, transparente)"
            ctx = GRUPOS if contexto is True else [c for c in contexto if c in GRUPOS]
            for gname in (GRUPOS[c] for c in ctx):
                for o in _membros(src.getObject(gname)):
                    if o.Name not in nomes:
                        _copia(dst, o, gc, transp=93, prefixo="ctx_")
        os.makedirs(OUT_DIR, exist_ok=True)
        path = os.path.join(OUT_DIR, arq + ".FCStd")
        dst.recompute()
        dst.saveAs(path)
        for o in alvo:
            bb = o.Shape.BoundBox
            print(f"  ok  {o.Name:32s} vol={o.Shape.Volume:10.1f} mm³  caixa={bb.XLength:.1f} x "
                  f"{bb.YLength:.1f} x {bb.ZLength:.1f}")
        print(f"==> {nome}: {len(alvo)} peça(s){' + contexto' if contexto else ''} -> "
              f"{os.path.relpath(path, ROOT)}")
        App.closeDocument(dst.Name)
    finally:
        App.closeDocument(src.Name)


_g = os.environ.get("GRUPO", "")
if _g:
    for _n in (GRUPOS if _g == "todos" else _g.split(",")):
        _c = os.environ.get("CTX", "")
        extrair(_n, True if _c == "1" else (_c.split(",") if _c else False))
