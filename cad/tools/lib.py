"""Consulta e cadastro da biblioteca de peças de fornecedor (cad/vendor/catalogo.toml).

    make lib                          lista o catálogo
    make lib Q="fim de curso"         busca no id, descrição, categoria e tags
    make lib ID=limit_switch_l1       caixa, furos/pinos e pontos no referencial de montagem
    make lib-add F=/caminho/x.step ID=nome    copia o STEP para cad/vendor/ e cria a entrada

O cadastro mostra a peça no referencial do próprio STEP; ajuste `origem`, `girar` e `pontos`
no catálogo e confira com `make lib ID=nome`.
"""
import os
import re
import shutil
import sys


def _pcb_raiz():
    for d in (os.environ.get("PCB_ROOT"),
              os.path.dirname(os.path.abspath(globals()["__file__"])) if "__file__" in globals() else None,
              os.getcwd()):
        while d:
            if os.path.isfile(os.path.join(d, "AGENTS.md")) and os.path.isdir(os.path.join(d, "cad")):
                return d
            d = None if os.path.dirname(d) == d else os.path.dirname(d)
    raise RuntimeError("raiz do pcb-laser não encontrada: defina PCB_ROOT")


sys.path.insert(0, os.path.join(_pcb_raiz(), "cad"))
from parts import biblioteca as B  # noqa: E402

q, id_, arq = (os.environ.get(k, "").strip() for k in ("LIB_Q", "LIB_ID", "LIB_F"))


def falha(msg):
    print(f"✗ {msg}")
    print("RESULTADO: FALHOU")


def main(q, id_, arq):
    if arq:
        if not re.fullmatch(r"[a-z0-9_]+", id_ or ""):
            return falha("informe ID=nome (minúsculas, dígitos e _), ex.: make lib-add F=x.step ID=nema17_40mm")
        arq = os.path.expanduser(arq)
        ext = os.path.splitext(arq)[1].lower()
        if ext in (".sldprt", ".sldasm"):
            return falha(f"{arq}: o FreeCAD não abre arquivos do SolidWorks. Exporte para STEP (AP214) no "
                  "SolidWorks ou importe no Onshape e baixe como STEP; depois rode de novo com o .step.")
        if ext not in (".step", ".stp"):
            return falha(f"{arq}: esperava .step ou .stp")
        if not os.path.isfile(arq):
            return falha(f"{arq} não existe")
        if id_ in B.catalogo():
            return falha(f"'{id_}' já está no catálogo")
        forma = B.ler_step(arq)
        if forma.isNull() or not forma.Solids:
            return falha(f"{arq}: STEP sem sólidos")
        destino = f"{id_}.step"
        shutil.copyfile(arq, os.path.join(B.VENDOR, destino))
        with open(B.CATALOGO, "a", encoding="utf-8") as f:
            f.write(f'\n[{id_}]\narquivo = "{destino}"\ndescricao = ""\ncategoria = ""\ntags = []\n'
                    f'fonte = "{os.path.basename(arq)}"\norigem = [0, 0, 0]\ngirar = []\nreferencial = ""\n\n'
                    f'[{id_}.pontos]\n')
        print(f"==> {destino} copiado e entrada [{id_}] criada em cad/vendor/catalogo.toml")
        print("    preencha descricao, categoria, tags, origem, girar, referencial e pontos")
        print(B.texto_info(B.info(forma)))
        print("RESULTADO: OK")
    elif id_:
        try:
            e = B.entrada(id_)
        except KeyError as ex:
            return falha(ex.args[0])
        print(f"==> {id_}: {e.get('descricao', '')}")
        print(f"  arquivo {e['arquivo']}   referencial: {e.get('referencial') or '(não descrito)'}")
        print(f"  origem {e.get('origem', [0, 0, 0])}   girar {e.get('girar', [])}")
        forma = B.peca(id_)
        print(B.texto_info(B.info(forma)))
        pts = e.get("pontos", {})
        if pts:
            print("  pontos:")
            for nome, p in pts.items():
                print(f"    {nome:16s} {tuple(p)}")
        print(f"  uso: from parts import biblioteca; s = biblioteca.peca('{id_}')")
        print("RESULTADO: OK")
    else:
        achadas = B.buscar(q)
        print(f"==> {len(achadas)} peça(s){' para ' + repr(q) if q else ''} em cad/vendor/catalogo.toml")
        for i, e in achadas:
            ok = os.path.isfile(os.path.join(B.VENDOR, e["arquivo"]))
            print(f"  {'' if ok else '✗ sem arquivo '}{i:24s} [{e.get('categoria', '')}] {e.get('descricao', '')}")
        print("RESULTADO: OK")


main(q, id_, arq)
