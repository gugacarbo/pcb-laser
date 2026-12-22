"""Verifica encaixe e inserção do pé real no perfil real modelado."""
import os
import math
import sys
sys.path.insert(0, os.path.join(os.environ['PCB_ROOT'], 'cad'))
import FreeCAD as App
import Part
from ponte import modulo
from parts._util import poly_face
profiles, fasteners = modulo('profiles'), modulo('fasteners')
try:
    pe_perfil = modulo('pe_perfil')
except ImportError:
    print('RESULTADO: FALHOU — peça de pé ausente')
    raise AssertionError('peça de pé ausente')

foot = pe_perfil.pe()
assert foot.isValid() and len(foot.Solids) == 1 and foot.Volume > 0
assert abs(foot.BoundBox.ZMin + 8.0) < 1e-6
for x in (-9.9, 9.9):
    for y in (0.1, 19.9):
        assert not foot.isInside(App.Vector(x, y, -4), 1e-7, False), 'canto não arredondado'
assert foot.isInside(App.Vector(0, 0.1, -4), 1e-7, False)
# Um furo obstruído, estreito ou um rebaixo raso deve falhar nestes testes.
hole = Part.makeCylinder(1.7, 13.7, App.Vector(0, 10, -8))
assert foot.common(hole).Volume < 1e-5, 'furo passante M3 obstruído'
recess = Part.makeCylinder(3.75, 4.7, App.Vector(0, 10, -8))
assert foot.common(recess).Volume < 1e-5, 'rebaixo insuficiente'
washer = fasteners.washer_din125(3.0)
washer.translate(App.Vector(0, 10, -3.9))
screw = fasteners.din912(3.0, 10.0)
screw.rotate(App.Vector(0, 0, 0), App.Vector(1, 0, 0), 180)
screw.translate(App.Vector(0, 10, -3.9))
assert washer.BoundBox.ZMin >= -8 and screw.BoundBox.ZMin >= -8
assert washer.BoundBox.ZMax <= -3.3 - 0.09, 'arruela impede curso de aperto'
assert foot.common(washer).Volume < 1e-5 and foot.common(screw).Volume < 1e-5
# A cavidade nominal precisa acomodar a porca e permanecer livre ao inserir no perfil.
r = 5.7 / math.sqrt(3)
points = [(r * math.cos(math.radians(30 + 60 * i)),
           10 + r * math.sin(math.radians(30 + 60 * i)), 3.2) for i in range(6)]
pocket = poly_face(points).extrude(App.Vector(0, 0, 2.5))
assert foot.common(pocket).Volume < 1e-5, 'alojamento sextavado insuficiente'
assert foot.isInside(App.Vector(2, 10, 3.15), 1e-7, False), 'alojamento mais profundo que 2,5 mm'
nut = fasteners.nut_din934(3.0)
nut.rotate(App.Vector(0, 0, 0), App.Vector(0, 0, 1), 30)
nut.translate(App.Vector(0, 10, 3.2))
assert nut.BoundBox.ZMax <= foot.BoundBox.ZMax + 1e-6
assert foot.common(nut).Volume < 1e-5, 'porca colide com pé'
rotated_nut = nut.copy()
rotated_nut.rotate(App.Vector(0, 10, 0), App.Vector(0, 0, 1), 30)
assert foot.common(rotated_nut).Volume > 0.01, 'alojamento não impede giro da porca'
rail = profiles.extrusion_2020(100, 'Y')
contact_screw = screw.copy()
contact_screw.translate(App.Vector(10, 30, 0))
assert contact_screw.common(rail).Volume < 1e-6
assert contact_screw.distToShape(rail)[0] < 1e-6, 'ponta não encosta no perfil'
loose_screw = contact_screw.copy()
loose_screw.translate(App.Vector(0, 0, -0.5))
assert loose_screw.distToShape(rail)[0] > 0.49, 'parafuso afrouxado não libera perfil' 
for y in (-20, -10, 0, 30, 80, 90, 100):
    positioned = foot.copy()
    positioned.translate(App.Vector(10, y, 0))
    assert positioned.common(rail).Volume < 0.01, 'interferência durante inserção'
    positioned_nut = nut.copy()
    positioned_nut.translate(App.Vector(10, y, 0))
    assert positioned_nut.common(rail).Volume < 0.01, 'porca colide com perfil durante inserção'
model = os.path.join(os.environ['PCB_ROOT'], 'build', 'mvp.FCStd')
if os.path.exists(model):
    doc = App.openDocument(model)
    feet = [o for o in doc.Objects if o.Name.startswith('Foot_Profile_') and o.Name.endswith('_print')]
    assert len(feet) == 4, 'a montagem deve conter quatro pés'
    assert all(o.Shape.isValid() and len(o.Shape.Solids) == 1 for o in feet)
    for obj in feet:
        bb = obj.Shape.BoundBox
        probe = Part.makeCylinder(1.7, bb.ZLength, App.Vector((bb.XMin + bb.XMax) / 2,
                                   (bb.YMin + bb.YMax) / 2, bb.ZMin))
        assert obj.Shape.common(probe).Volume < 1e-5, 'pé montado sem furo passante'
        mounted_pocket = pocket.copy()
        mounted_pocket.translate(App.Vector((bb.XMin + bb.XMax) / 2, bb.YMin, 0))
        assert obj.Shape.common(mounted_pocket).Volume < 1e-5, 'pé montado sem alojamento da porca'
        point = App.Vector((bb.XMin + bb.XMax) / 2 + 2, bb.YMin + 10, 3.15)
        assert obj.Shape.isInside(point, 1e-7, False), 'profundidade do alojamento incorreta na montagem'
    for suffix in ('Scr_M3x10_DIN912', 'Washer_M3_DIN125', 'Nut_M3_DIN934'):
        items = [o for o in doc.Objects if o.Name.startswith('FootFix_') and o.Name.endswith(suffix)]
        assert len(items) == 4, 'cada pé deve ter um ' + suffix
        assert all(o.Shape.isValid() and len(o.Shape.Solids) == 1 for o in items)
        for item in items:
            bb = item.Shape.BoundBox
            assert bb.ZMin >= -8.0001, 'fixador ultrapassa a sola'
            for rail_obj in (doc.getObject('Frame_Y_L'), doc.getObject('Frame_Y_R')):
                assert item.Shape.common(rail_obj.Shape).Volume < 0.01, 'fixador colide com o perfil'
            if suffix == 'Scr_M3x10_DIN912':
                rails = (doc.getObject('Frame_Y_L'), doc.getObject('Frame_Y_R'))
                assert min(item.Shape.distToShape(r.Shape)[0] for r in rails) < 1e-6, 'parafuso não encosta no perfil'
    pads = [o for o in doc.Objects if o.Name.startswith('FootRubber_')]
    assert len(pads) == 4, 'a montagem deve ter quatro borrachas'
    for pad in pads:
        bb = pad.Shape.BoundBox
        assert pad.Shape.isValid() and len(pad.Shape.Solids) == 1
        assert abs(bb.ZMin + 10) < 1e-6 and abs(bb.ZMax + 8) < 1e-6
        hole = Part.makeCylinder(4, 2, App.Vector((bb.XMin + bb.XMax)/2,
                                                   (bb.YMin + bb.YMax)/2, -10))
        assert pad.Shape.common(hole).Volume < 1e-5, 'borracha obstrui acesso'
        matches = [o for o in feet if abs(o.Shape.BoundBox.Center.x - bb.Center.x) < 1e-5 and
                   abs(o.Shape.BoundBox.Center.y - bb.Center.y) < 1e-5]
        assert len(matches) == 1 and pad.Shape.distToShape(matches[0].Shape)[0] < 1e-6
        assert pad.Shape.common(matches[0].Shape).Volume < 1e-6
    App.closeDocument(doc.Name)
    import csv
    with open(os.path.join(os.environ['PCB_ROOT'], 'build', 'bom_v2.csv'), newline='') as stream:
        rows = list(csv.reader(stream))
    assert any('Borracha adesiva para pé' in row and '4' in row for row in rows), 'BOM sem quatro borrachas'
    assert any('Pé para perfil 2020' in row and '4' in row for row in rows), 'BOM sem quatro pés impressos' 
print('RESULTADO: OK — pé válido e inserção sem interferência')
