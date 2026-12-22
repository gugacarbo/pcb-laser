"""Processo que atende o FreeCAD (cad/ponte.py): uma linha JSON por pedido e por resposta.

Pedido: {mod, nome, args|null, kwargs, chave, pasta}; args null lê o atributo. As formas são
gravadas em <pasta>/<chave>.NNN.brep. Encerra quando a entrada fecha.
"""
import contextlib
import importlib
import io
import json
import os
import sys
import traceback

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build123d import Shape, Vector, export_brep  # noqa: E402

import _comum  # noqa: E402,F401  (marca o ambiente para ponte.modulo)


def ler(x):
    if isinstance(x, list):
        return [ler(i) for i in x]
    if not isinstance(x, dict):
        return x
    (t, v), = x.items()
    if t == "V":
        return Vector(*v)
    if t == "T":
        return tuple(ler(i) for i in v)
    return {ler(k): ler(i) for k, i in v}


def escrever(x, pedido, n):
    if x is None or isinstance(x, (bool, int, float, str)):
        return x
    if isinstance(x, Vector):
        return {"V": [x.X, x.Y, x.Z]}
    if isinstance(x, Shape):
        nome = f"{pedido['chave']}.{n[0]:03d}.brep"
        n[0] += 1
        if not export_brep(x, os.path.join(pedido["pasta"], nome)):
            raise OSError(f"não gravou {nome}")
        return {"S": nome}
    if isinstance(x, dict):
        return {"D": [[escrever(k, pedido, n), escrever(v, pedido, n)] for k, v in x.items()]}
    if isinstance(x, tuple):
        return {"T": [escrever(i, pedido, n) for i in x]}
    if isinstance(x, list):
        return [escrever(i, pedido, n) for i in x]
    raise TypeError(f"retorno não suportado: {type(x).__name__}")


def atender(pedido):
    saida = io.StringIO()
    with contextlib.redirect_stdout(saida):
        m = importlib.import_module(pedido["mod"])
        if not hasattr(m, pedido["nome"]):
            return dict(falta=True, saida="")
        x = getattr(m, pedido["nome"])
        if pedido["args"] is None:
            if callable(x):
                return dict(funcao=True, saida="")
        else:
            x = x(*ler(pedido["args"]), **ler(pedido["kwargs"]))
        valor = escrever(x, pedido, [0])
    return dict(valor=valor, saida=saida.getvalue())


def main():
    canal = os.fdopen(os.dup(1), "w", encoding="utf-8")
    os.dup2(2, 1)                                     # nada além das respostas sai no canal
    for linha in sys.stdin:
        try:
            r = atender(json.loads(linha))
        except Exception as e:
            traceback.print_exc()
            r = dict(erro=f"{type(e).__name__}: {e}")
        canal.write(json.dumps(r) + "\n")
        canal.flush()


if __name__ == "__main__":
    main()
