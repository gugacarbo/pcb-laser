"""Na GUI do FreeCAD: aplica as cores gravadas nas peças (propriedades Cor/Transparencia/Oculto).

Use no console Python (ou pelo MCP, execute_code):
    exec(open("/home/gustavo/apps/pcb-laser/cad/tools/cores.py").read())
    abrir("mesa/carro")    # subgrupo (make grupo G=mesa/carro)
    abrir("base")          # abre build/grupos/base.FCStd colorido (gere antes: make grupo G=base)
    abrir("mvp")           # abre build/mvp.FCStd (a montagem do ciclo do make) colorida
    colorir()              # só pinta o documento ativo (ex.: cad/mvp.FCStd gerado sem interface)

Ao rodar de novo o make, recarregue com abrir(...) (fecha e reabre o documento).
"""
import os

import FreeCAD as App

_ROOT = "/home/gustavo/apps/pcb-laser"


def colorir(doc=None):
    doc = doc or App.ActiveDocument
    if not App.GuiUp:
        print("cores.py: só tem efeito na GUI")
        return
    n = 0
    for o in doc.Objects:
        if hasattr(o, "Cor") and o.ViewObject:
            o.ViewObject.ShapeColor = o.Cor
            o.ViewObject.Transparency = getattr(o, "Transparencia", 0)
            o.ViewObject.Visibility = not getattr(o, "Oculto", False)
            n += 1
        elif hasattr(o, "Group") and o.ViewObject:
            o.ViewObject.Visibility = True
    print(f"cores.py: {n} peça(s) coloridas em {doc.Name}")


def abrir(nome="mvp"):
    path = (os.path.join(_ROOT, "build", "mvp.FCStd") if nome == "mvp"
            else os.path.join(_ROOT, "build", "grupos", nome.replace("/", "_") + ".FCStd"))
    for d in list(App.listDocuments().values()):
        if os.path.abspath(d.FileName or "") == path:
            App.closeDocument(d.Name)
    doc = App.openDocument(path)
    colorir(doc)
    if App.GuiUp:
        import FreeCADGui as Gui
        Gui.ActiveDocument.ActiveView.viewIsometric()
        Gui.SendMsgToActiveView("ViewFit")
    return doc
