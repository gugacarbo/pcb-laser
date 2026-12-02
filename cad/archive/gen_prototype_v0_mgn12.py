"""Gerador do protótipo do PCB Laser (polígono + mesa Y) para FreeCAD.

Uso dentro do FreeCAD (console Python ou via MCP):
    exec(open("/home/gustavo/apps/pcb-laser/cad/gen_prototype.py").read())

O script apaga e recria todos os objetos do documento "main" a partir de P.
Edite os parâmetros abaixo e rode de novo.

Eixos:
    X = direção da varredura (linha do polígono)
    Y = curso da mesa (frente = Y 0, fundos = Y máx; motor nos fundos)
    Z = para cima
"""
import math
import sys

import FreeCAD as App
import Part

_CAD_DIR = "/home/gustavo/apps/pcb-laser/cad"
if _CAD_DIR not in sys.path:
    sys.path.insert(0, _CAD_DIR)
# recarrega sempre a biblioteca de peças (edições em cad/parts/ entram na hora)
for _k in [k for k in sys.modules if k == "parts" or k.startswith("parts.")]:
    del sys.modules[_k]
from parts import fasteners, linear_motion, motors, profiles  # noqa: E402
from parts._util import moved, placed  # noqa: E402

P = dict(
    # --- placa / área útil ---
    board_x=100.0, board_y=150.0, board_t=1.6,
    # --- mesa ---
    table_x=140.0, table_y=180.0, table_t=6.0,
    table_pos=210.0,          # posição Y do centro da mesa (anima o curso)
    # --- estrutura 2020 ---
    ext=20.0,
    frame_x=320.0,            # largura externa (X)
    frame_y=420.0,            # comprimento externo (Y)
    rail_beam_x=55.0,         # ±X dos perfis que carregam os trilhos
    # --- trilho MGN12 ---
    rail_w=12.0, rail_h=8.0,
    carr_w=27.0, carr_l=45.4, carr_h=13.0,   # altura total base->topo carro
    # --- fuso T8 / motor ---
    screw_d=8.0, screw_z=40.0, nut_flange_d=22.0, nut_l=15.0,
    screw_pitch=2.0,          # passo do filete Tr8
    screw_starts=1,           # entradas: 1 -> Tr8x2 (avanço 2) · 4 -> Tr8x8 (avanço 8)
    screw_threaded=True,      # False = cilindro liso (gera mais rápido)
    nema=42.3, nema_l=40.0, coupler_d=19.0, coupler_l=25.0,
    # --- óptica / LSU (placeholder) ---
    scan_y=210.0,             # Y da linha de varredura
    scan_len=100.0,           # comprimento útil da linha
    lsu_x=220.0, lsu_y=130.0, lsu_z=50.0,
    lsu_focus=80.0,           # distância fundo da LSU -> plano focal
    bridge_gap=80.0,          # vão entre as travessas sob a LSU (passa o feixe)
)

DOC_NAME = "main_v0_mgn12"
DOC_PATH = "/home/gustavo/apps/pcb-laser/cad/archive/main_v0_mgn12.FCStd"

COL = dict(
    alu=(0.75, 0.77, 0.80), steel=(0.35, 0.37, 0.40), black=(0.12, 0.12, 0.12),
    pcb=(0.10, 0.45, 0.20), copper=(0.80, 0.50, 0.25), lsu=(0.85, 0.82, 0.72),
    beam=(0.55, 0.20, 0.95), print=(0.95, 0.55, 0.10), table=(0.55, 0.58, 0.62),
    red=(0.75, 0.10, 0.10), zinc=(0.60, 0.62, 0.58),
)


def V(x, y, z):
    return App.Vector(x, y, z)


def get_doc():
    try:
        doc = App.getDocument(DOC_NAME)
    except Exception:
        import os
        doc = App.openDocument(DOC_PATH) if os.path.exists(DOC_PATH) else App.newDocument(DOC_NAME)
    for o in list(doc.Objects):
        try:
            doc.removeObject(o.Name)
        except Exception:
            pass
    return doc


class Builder:
    def __init__(self, doc):
        self.doc = doc
        self.groups = {}

    def group(self, name, label):
        g = self.doc.addObject("App::DocumentObjectGroup", name)
        g.Label = label
        self.groups[name] = g
        return g

    def add(self, grp, name, shape, color, transp=0):
        o = self.doc.addObject("Part::Feature", name)
        o.Shape = shape
        self.groups[grp].addObject(o)
        if App.GuiUp:
            o.ViewObject.ShapeColor = color
            o.ViewObject.Transparency = transp
        return o

    def box(self, grp, name, x0, y0, z0, dx, dy, dz, color, transp=0):
        return self.add(grp, name, Part.makeBox(dx, dy, dz, V(x0, y0, z0)), color, transp)

    def cyl_y(self, grp, name, x, y0, z, d, length, color):
        return self.add(grp, name, Part.makeCylinder(d / 2, length, V(x, y0, z), V(0, 1, 0)), color)

    def cyl_z(self, grp, name, x, y, z0, d, length, color):
        return self.add(grp, name, Part.makeCylinder(d / 2, length, V(x, y, z0), V(0, 0, 1)), color)


def extrusion(length, axis):
    """Perfil 2020 real (B-type rasgo 6), canto mínimo na origem."""
    return profiles.extrusion_2020(length, axis)


X_, Y_, Z_ = (1, 0, 0), (0, 1, 0), (0, 0, 1)


def neg(v):
    return tuple(-c for c in v)


def cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


class JointCollector:
    """Acumula juntas em L (cantoneira + 2 parafusos + 2 porcas T)."""

    def __init__(self):
        self.brackets, self.screws, self.tnuts = [], [], []
        self._cache = {}

    def add(self, origin, v, w, axis_a, axis_b):
        """origin: canto interno da junta; w: normal da superfície A (sai do
        perfil A); v: normal da superfície B (sai do perfil B)."""
        key = (axis_a, axis_b)
        if key not in self._cache:
            self._cache[key] = fasteners.corner_joint_2020(axis_a, axis_b)
        j = self._cache[key]
        u = cross(v, w)
        self.brackets.append(placed(j["bracket"], origin, u, v, w))
        self.screws += [placed(s, origin, u, v, w) for s in j["screws"]]
        self.tnuts += [placed(n, origin, u, v, w) for n in j["tnuts"]]


def build():
    doc = get_doc()
    B = Builder(doc)
    e = P["ext"]
    fx, fy = P["frame_x"], P["frame_y"]

    # ---------------- Estrutura ----------------
    B.group("G_Frame", "Estrutura 2020")
    # travessas X na base (z 0..20), nas pontas
    for name, y0 in (("Frame_X_Front", 0.0), ("Frame_X_Back", fy - e)):
        s = extrusion(fx, "X"); s.translate(V(-fx / 2, y0, 0))
        B.add("G_Frame", name, s, COL["alu"])
    # longarinas Y sobre as travessas (z 20..40)
    z_beam = e
    for name, xc in (("Frame_Y_OutL", -fx / 2 + e / 2), ("Frame_Y_OutR", fx / 2 - e / 2),
                     ("Frame_Y_RailL", -P["rail_beam_x"]), ("Frame_Y_RailR", P["rail_beam_x"])):
        s = extrusion(fy, "Y"); s.translate(V(xc - e / 2, 0, z_beam))
        B.add("G_Frame", name, s, COL["alu"])
    top_beam = z_beam + e  # 40

    # ---------------- Mesa Y ----------------
    B.group("G_Stage", "Mesa Y")
    rail_len = fy - 2 * e - 20
    tp = P["table_pos"]
    carr_body, carr_caps = linear_motion.mgn12h_carriage()
    for side, xc in (("L", -P["rail_beam_x"]), ("R", P["rail_beam_x"])):
        B.add("G_Stage", f"Rail_MGN12_{side}", moved(linear_motion.mgn12_rail(rail_len), xc, e + 10, top_beam), COL["steel"])
        B.add("G_Stage", f"Carriage_MGN12H_{side}", moved(carr_body, xc, tp, top_beam), COL["steel"])
        B.add("G_Stage", f"Carriage_Caps_{side}", moved(carr_caps, xc, tp, top_beam), COL["red"])
    z_table = top_beam + P["carr_h"]
    table = Part.makeBox(P["table_x"], P["table_y"], P["table_t"],
                         V(-P["table_x"] / 2, tp - P["table_y"] / 2, z_table))
    # furos M3 para os carros (padrão 20 × 20 do MGN12H)
    for xc in (-P["rail_beam_x"], P["rail_beam_x"]):
        for sx in (-1, 1):
            for sy in (-1, 1):
                table = table.cut(Part.makeCylinder(1.7, P["table_t"], V(xc + sx * 10, tp + sy * 10, z_table)))
    B.add("G_Stage", "Table", table, COL["table"])
    z_board = z_table + P["table_t"]
    B.box("G_Stage", "PCB_Board", -P["board_x"] / 2, tp - P["board_y"] / 2, z_board,
          P["board_x"], P["board_y"], P["board_t"], COL["pcb"])
    z_focus = z_board + P["board_t"]

    # --- fuso T8, porca, suporte da porca ---
    sz = P["screw_z"]
    plate_t = 5.0
    shaft_tip = fy + plate_t - 24.0                 # ponta do eixo do NEMA17 (eixo de 24 mm)
    coupler_y0 = shaft_tip - P["coupler_l"] / 2     # acoplador centrado na ponta do eixo
    screw_y0, screw_y1 = 0.0, shaft_tip - 0.5       # fuso termina 0,5 mm antes do eixo
    sc_core, sc_thr = linear_motion.t8_screw(screw_y1 - screw_y0, P["screw_pitch"],
                                             int(P["screw_starts"]), P["screw_threaded"])
    B.add("G_Stage", "LeadScrew_Tr8_core", moved(sc_core, 0, screw_y0, sz), COL["steel"])
    if sc_thr.Solids:
        B.add("G_Stage", "LeadScrew_Tr8_thread", moved(sc_thr, 0, screw_y0, sz), COL["steel"])
    br_t = 16.0                                     # espessura do suporte (Y)
    br_y0 = tp - br_t / 2
    B.add("G_Stage", "Nut_T8", moved(linear_motion.t8_flange_nut(), 0, br_y0, sz), COL["copper"])
    bracket = Part.makeBox(32, br_t, z_table - (sz - 14), V(-16, br_y0, sz - 14))
    bracket = bracket.cut(Part.makeCylinder(5.3, br_t, V(0, br_y0, sz), V(0, 1, 0)))
    for k in range(4):
        a = math.radians(45 + 90 * k)
        bracket = bracket.cut(Part.makeCylinder(1.4, 10, V(8 * math.cos(a), br_y0, sz + 8 * math.sin(a)), V(0, 1, 0)))
    B.add("G_Stage", "NutBracket_print", bracket, COL["print"])

    # --- motor nos fundos: placa, NEMA17, acoplador ---
    plate_h = sz + 26.0
    plate = Part.makeBox(60, plate_t, plate_h, V(-30, fy, 0))
    plate = plate.cut(Part.makeCylinder(11.5, plate_t, V(0, fy, sz), V(0, 1, 0)))
    for sx in (-1, 1):
        for szz in (-1, 1):
            plate = plate.cut(Part.makeCylinder(1.7, plate_t, V(sx * 15.5, fy, sz + szz * 15.5), V(0, 1, 0)))
    for sx in (-1, 1):  # fixação na travessa traseira (M5 no rasgo)
        plate = plate.cut(Part.makeCylinder(2.7, plate_t, V(sx * 22, fy, e / 2), V(0, 1, 0)))
    B.add("G_Stage", "MotorPlate", plate, COL["print"])
    m_body, m_shaft = motors.nema17(P["nema_l"])
    for shp, nm, col in ((m_body, "NEMA17_Y", COL["black"]), (m_shaft, "NEMA17_Y_Shaft", COL["alu"])):
        s = shp.copy()
        s.rotate(V(0, 0, 0), V(1, 0, 0), 90)       # +Z -> -Y
        s.translate(V(0, fy + plate_t, sz))
        B.add("G_Stage", nm, s, col)
    B.add("G_Stage", "Coupler_5x8", moved(linear_motion.coupler_5x8(P["coupler_l"], P["coupler_d"]),
                                           0, coupler_y0, sz), COL["alu"])

    # --- mancal KP08 na frente, sobre calço impresso ---
    kp_h, kp_b = linear_motion.kp08()
    kp_y = 10.5
    B.add("G_Stage", "KP08_Housing", moved(kp_h, 0, kp_y, sz), COL["zinc"])
    B.add("G_Stage", "KP08_Bearing", moved(kp_b, 0, kp_y, sz), COL["steel"])
    shim_z0 = e
    shim_h = (sz - 15.0) - shim_z0
    if shim_h > 0:
        B.box("G_Stage", "KP08_Shim_print", -32, kp_y - 8, shim_z0, 64, 16, shim_h, COL["print"])

    # ---------------- Ponte / LSU ----------------
    B.group("G_Optics", "Óptica (LSU placeholder)")
    z_lsu = z_focus + P["lsu_focus"]
    up_len = (z_lsu - e) - top_beam
    sy = P["scan_y"]
    bridge_y = (sy - P["bridge_gap"] / 2 - e / 2, sy + P["bridge_gap"] / 2 + e / 2)
    for i, yc in enumerate(bridge_y):
        for side, xc in (("L", -fx / 2 + e / 2), ("R", fx / 2 - e / 2)):
            s = extrusion(up_len, "Z"); s.translate(V(xc - e / 2, yc - e / 2, top_beam))
            B.add("G_Frame", f"Upright_{side}{i}", s, COL["alu"])
        s = extrusion(fx, "X"); s.translate(V(-fx / 2, yc - e / 2, z_lsu - e))
        B.add("G_Frame", f"Bridge_X{i}", s, COL["alu"])

    B.box("G_Optics", "LSU_Placeholder", -P["lsu_x"] / 2, sy - P["lsu_y"] / 2, z_lsu,
          P["lsu_x"], P["lsu_y"], P["lsu_z"], COL["lsu"], transp=40)
    # janela de saída e polígono (indicativos)
    B.box("G_Optics", "LSU_Window", -P["scan_len"] / 2 - 10, sy - 4, z_lsu - 0.5,
          P["scan_len"] + 20, 8, 0.5, COL["beam"])
    B.cyl_z("G_Optics", "Polygon_Mirror", -60, sy + 30, z_lsu + 10, 30, 6, COL["steel"])
    B.cyl_z("G_Optics", "Polygon_Motor", -60, sy + 30, z_lsu + 2, 40, 8, COL["black"])
    B.cyl_y("G_Optics", "Laser_TO18", 80, sy + 40, z_lsu + 20, 5.6, 8, COL["beam"])
    B.cyl_y("G_Optics", "Laser_Holder", 80, sy + 48, z_lsu + 20, 14, 20, COL["print"])

    # leque do feixe (visual): triângulo extrudado em Y
    half = P["scan_len"] / 2
    tri = Part.makePolygon([V(0, sy - 0.3, z_lsu), V(-half, sy - 0.3, z_focus),
                            V(half, sy - 0.3, z_focus), V(0, sy - 0.3, z_lsu)])
    fan = Part.Face(tri).extrude(V(0, 0.6, 0))
    B.add("G_Optics", "Beam_Fan", fan, COL["beam"], transp=60)
    B.box("G_Optics", "Scan_Line", -half, sy - 0.3, z_focus, P["scan_len"], 0.6, 0.2, COL["beam"])

    # ---------------- Fixações: cantoneiras + parafusos + porcas T ----------------
    # Convenção (ver parts/fasteners.py): origin = canto interno da junta,
    # w = normal que sai da superfície A, v = normal que sai da superfície B.
    J = JointCollector()
    xo = fx / 2 - e                       # face interna das longarinas externas (140)
    xr0, xr1 = P["rail_beam_x"] - e / 2, P["rail_beam_x"] + e / 2   # perfil do trilho (45..65)
    # 1) longarinas Y sobre travessas X (base) — perna A na travessa, B na longarina
    for yc in (e / 2, fy - e / 2):
        J.add((-xo, yc, e), X_, Z_, "y", "x")          # externa esquerda, lado interno
        J.add((xo, yc, e), neg(X_), Z_, "y", "x")      # externa direita, lado interno
        J.add((-xr1, yc, e), neg(X_), Z_, "y", "x")    # trilho esquerdo, lado externo
        J.add((xr1, yc, e), X_, Z_, "y", "x")          # trilho direito, lado externo
    # 2) colunas sobre as longarinas externas — frente e trás de cada coluna
    for yc in bridge_y:
        for xc in (-fx / 2 + e / 2, fx / 2 - e / 2):
            J.add((xc, yc - e / 2, top_beam), neg(Y_), Z_, "y", "z")
            J.add((xc, yc + e / 2, top_beam), Y_, Z_, "y", "z")
    # 3) travessas da ponte sobre as colunas — lado interno, sob a travessa
    z_br = z_lsu - e
    for yc in bridge_y:
        J.add((-xo, yc, z_br), neg(Z_), X_, "y", "z")
        J.add((xo, yc, z_br), neg(Z_), neg(X_), "y", "z")

    B.group("G_Fix", "Fixações (cantoneiras, M5, porcas T)")
    for i, s in enumerate(J.brackets):
        B.add("G_Fix", f"Bracket_2020_{i:02d}", s, COL["zinc"])
    B.add("G_Fix", f"Screws_ISO7380_M5x8_x{len(J.screws)}", Part.makeCompound(J.screws), COL["black"])
    B.add("G_Fix", f"TNuts_M5_slot6_x{len(J.tnuts)}", Part.makeCompound(J.tnuts), COL["steel"])

    # ---------------- BOM (planilha) ----------------
    bom = doc.addObject("Spreadsheet::Sheet", "BOM")
    items = [
        ("Perfil 2020 B-type rasgo 6", f"{fx:.0f} mm", 4),
        ("Perfil 2020 B-type rasgo 6", f"{fy:.0f} mm", 4),
        ("Perfil 2020 B-type rasgo 6", f"{up_len:.1f} mm", 4),
        ("Trilho MGN12", f"{rail_len:.0f} mm", 2),
        ("Carro MGN12H", "", 2),
        (f"Fuso trapezoidal Tr8x{P['screw_pitch'] * P['screw_starts']:.0f} "
         f"({int(P['screw_starts'])} entrada(s)) + porca de flange", f"{screw_y1 - screw_y0:.0f} mm", 1),
        ("Acoplador 5x8", "", 1),
        ("Mancal KP08", "", 1),
        ("Motor NEMA17", f"{P['nema_l']:.0f} mm", 1),
        ("Cantoneira 2020", "", len(J.brackets)),
        ("Parafuso ISO 7380 M5x8", "", len(J.screws)),
        ("Porca T M5 rasgo 6", "", len(J.tnuts)),
    ]
    bom.set("A1", "Item"); bom.set("B1", "Medida"); bom.set("C1", "Qtd")
    for r, (it, med, q) in enumerate(items, start=2):
        bom.set(f"A{r}", it); bom.set(f"B{r}", med); bom.set(f"C{r}", str(q))

    # ---------------- Parâmetros (planilha) ----------------
    sh = doc.addObject("Spreadsheet::Sheet", "Params")
    derived = dict(z_focus=z_focus, z_lsu_bottom=z_lsu, upright_len=up_len, rail_len=rail_len)
    row = 1
    sh.set("A1", "Parâmetro"); sh.set("B1", "Valor (mm)")
    for k, v in list(P.items()) + [("--derivados--", "")] + list(derived.items()):
        row += 1
        sh.set(f"A{row}", str(k)); sh.set(f"B{row}", str(round(v, 2)) if v != "" else "")

    doc.recompute()
    doc.saveAs(DOC_PATH)
    if App.GuiUp:
        import FreeCADGui as Gui
        Gui.SendMsgToActiveView("ViewFit")
    print("z_focus=%.1f  z_lsu=%.1f  upright=%.1f  rail=%.1f" % (z_focus, z_lsu, up_len, rail_len))
    return doc


build()
