"""Marca no FreeCAD aberto a parede mínima de cada peça impressa, a partir da última checagem.

Rode `cad/checar.sh` antes (ele grava .cache/paredes_marcas.json). Depois, no console Python do
FreeCAD, com o documento "mvp" aberto:

    __file__ = "<repo>/cad/analise/marcar_paredes.py"; exec(open(__file__).read())

Para escolher o que marcar, defina antes do exec (opcional):

    PECAS = "mesa"            # mesa + cabeceiras; ou "lsu", "todas" (padrão), ou uma tupla de
                              # prefixos de nome, ex. ("End_", "NutBracket")
    SO_PROBLEMAS = True       # só as que deram aviso ou reprovaram
    LIMPAR = True             # só apaga as marcas e sai

(Essas variáveis ficam no console: `del LIMPAR` etc. para voltar ao padrão.)

Cada peça ganha, no grupo "Paredes mínimas": um ponto na superfície, o segmento que atravessa a
parede (do ponto até o outro lado) e uma etiqueta com o nome e a espessura. Cor: vermelho
reprova, laranja aviso, verde ok. As peças marcadas ficam semitransparentes para ver paredes
internas. Para ir até uma marca: selecione-a na árvore e use Ver seleção (V, S).

As marcas não fazem parte do modelo: o gen_mvp.py não as cria e uma nova geração as apaga. Se a
peça mudou depois da checagem, o script avisa (a marca estaria no lugar antigo).
"""
import json
import os
import sys

import FreeCAD as App
import Part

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


CAD_DIR = os.path.join(_pcb_raiz(), "cad")
MARKS = os.path.join(os.path.dirname(CAD_DIR), ".cache", "paredes_marcas.json")
PREFIX = "WallMin_"
GRUPOS = {
    "mesa": ("End_", "LM8LUU_Block", "NutBracket", "Reg_"),
    "lsu": ("LSU_", "Post_", "BeamMon_"),
    "todas": None,
}
COR = {"reprova": (0.85, 0.0, 0.0), "aviso": (1.0, 0.5, 0.0), "ok": (0.0, 0.6, 0.15)}


def limpar(doc):
    for o in [o for o in doc.Objects if o.Name.startswith(PREFIX)]:
        doc.removeObject(o.Name)


def _filtro(pecas):
    if pecas is None or isinstance(pecas, str):
        return GRUPOS[pecas or "todas"]
    return tuple(pecas)


def marcar(doc=None, pecas=None, so_problemas=False, transparencia=55):
    doc = doc or App.ActiveDocument
    if doc is None:
        raise RuntimeError("abra o mvp.FCStd antes")
    if not os.path.exists(MARKS):
        raise RuntimeError("sem .cache/paredes_marcas.json: rode cad/checar.sh antes")
    with open(MARKS) as f:
        data = json.load(f)
    if CAD_DIR not in sys.path:
        sys.path.insert(0, CAD_DIR)
    limpar(doc)
    pref = _filtro(pecas)
    grp = doc.addObject("App::DocumentObjectGroup", PREFIX + "Grupo")
    grp.Label = "Paredes mínimas"
    V = App.Vector
    n, velhas = 0, []
    for m in data["marks"]:
        name = m["name"]
        if pref and not name.startswith(pref):
            continue
        if so_problemas and m["status"] == "ok":
            continue
        o = doc.getObject(name)
        if o is None or m["at"] is None:
            continue
        p, q = V(*m["at"]), V(*m["to"])
        # a peça mudou depois da checagem? (o ponto tem de estar na superfície dela)
        if o.Shape.distToShape(Part.Vertex(p))[0] > 0.05:
            velhas.append(name)
        tag = name.replace("_print", "")
        cor = COR.get(m["status"], COR["ok"])
        ln = doc.addObject("Part::Feature", f"{PREFIX}{tag}_linha")
        ln.Shape = Part.makeLine(p, q)
        ln.Label = f"{tag}: {m['min']:.2f} mm"
        sp = doc.addObject("Part::Feature", f"{PREFIX}{tag}_ponto")
        sp.Shape = Part.makeSphere(0.7, p)
        sp.Label = f"{tag}: ponto"
        c = o.Shape.BoundBox.Center
        d = V(p.x - c.x, p.y - c.y, 0)
        d = V(0, -1, 0) if d.Length < 1e-6 else d.normalize()
        lb = doc.addObject("App::AnnotationLabel", f"{PREFIX}{tag}_etiqueta")
        lb.LabelText = [tag, f"parede {m['min']:.2f} mm ({m['status']})"]
        lb.BasePosition = p
        lb.TextPosition = p + d * 15 + V(0, 0, 12)
        for x in (ln, sp, lb):
            grp.addObject(x)
        if App.GuiUp:
            ln.ViewObject.LineColor = cor
            ln.ViewObject.LineWidth = 5
            sp.ViewObject.ShapeColor = cor
            lb.ViewObject.TextColor = cor
            lb.ViewObject.BackgroundColor = (1.0, 1.0, 1.0)
            lb.ViewObject.FontSize = 13
            o.ViewObject.Transparency = transparencia
            o.ViewObject.Visibility = True
        n += 1
    doc.recompute()
    print(f"{n} peça(s) marcada(s) no grupo 'Paredes mínimas' (checagem de {MARKS})")
    if velhas:
        print("ATENÇÃO: estas peças mudaram depois da checagem; rode cad/checar.sh e marque de novo:",
              ", ".join(velhas))
    return n


_doc = App.ActiveDocument
if globals().get("LIMPAR"):
    limpar(_doc)
    _doc.recompute()
    print("marcas apagadas")
else:
    marcar(_doc, globals().get("PECAS"), bool(globals().get("SO_PROBLEMAS")))
