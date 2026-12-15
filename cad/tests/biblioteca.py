"""Verifica o catálogo de peças de fornecedor (cad/vendor/catalogo.toml) e o módulo biblioteca."""
import os
import sys
sys.path.insert(0, os.path.join(os.environ['PCB_ROOT'], 'cad'))
import FreeCAD as App
from parts import biblioteca as B

cat = B.catalogo()
assert cat, 'catálogo vazio'
erros = []
for id_, e in sorted(cat.items()):
    for campo in ('arquivo', 'descricao', 'categoria', 'referencial'):
        if not e.get(campo):
            erros.append(f'{id_}: campo "{campo}" vazio')
    if not os.path.isfile(os.path.join(B.VENDOR, e.get('arquivo', ''))):
        erros.append(f'{id_}: arquivo {e.get("arquivo")} ausente em cad/vendor/')
        continue
    s = B.peca(id_)
    if s.isNull() or not s.isValid() or not s.Solids:
        erros.append(f'{id_}: forma inválida ou sem sólidos')
        continue
    # peca() devolve cópia: mexer no resultado não pode alterar a próxima chamada
    s.translate(App.Vector(100, 0, 0))
    if abs(B.peca(id_).BoundBox.XMin - (s.BoundBox.XMin - 100)) > 1e-6:
        erros.append(f'{id_}: peca() devolveu a forma do cache sem copiar')
    # o referencial é o STEP com origem e girar aplicados
    bruto = B.no_referencial(B.ler_step(os.path.join(B.VENDOR, e['arquivo'])), e)
    if abs(bruto.Volume - B.peca(id_).Volume) > 1e-3 or not bruto.BoundBox.isInside(B.peca(id_).BoundBox.Center):
        erros.append(f'{id_}: cache BREP diferente do STEP no referencial')
    for nome in e.get('pontos', {}):
        p = B.ponto(id_, nome)
        bb = B.peca(id_).BoundBox
        bb.enlarge(1.0)
        if not bb.isInside(p):
            erros.append(f'{id_}: ponto {nome} {tuple(p)} fora da caixa da peça')

# micro chave: o referencial do catálogo é o que cabeceira.py espera (alavanca e rolete em -Y,
# rolete em -X, base em z = 0) e os furos M2 batem com cilindros Ø2,2 reais do modelo
ms = B.peca('limit_switch_l1')
bb = ms.BoundBox
assert abs(bb.YMin + 8.757) < 0.01 and abs(bb.YMax - 6.125) < 0.01, 'micro chave: Y fora do referencial'
assert abs(bb.XMin + 9.804) < 0.01 and abs(bb.ZMax - 5.76) < 0.01, 'micro chave: X/Z fora do referencial'
furos = [c for c in B.info(ms)['cilindros'] if c[0] == 'furo' and abs(2 * c[1] - 2.2) < 0.01]
for nome in ('furo_esq', 'furo_dir'):
    p = B.ponto('limit_switch_l1', nome)
    if not any(abs(c[2].x - p.x) < 0.01 and abs(c[2].y - p.y) < 0.01 for c in furos):
        erros.append(f'limit_switch_l1: {nome} não coincide com um furo Ø2,2 do modelo')

# SolidWorks não entra: o catálogo só aceita STEP
for id_, e in cat.items():
    if os.path.splitext(e.get('arquivo', ''))[1].lower() not in ('.step', '.stp'):
        erros.append(f'{id_}: arquivo não é STEP')

for m in erros:
    print(f'✗ {m}')
print('RESULTADO: FALHOU' if erros else f'RESULTADO: OK — {len(cat)} peça(s) de biblioteca válidas')
