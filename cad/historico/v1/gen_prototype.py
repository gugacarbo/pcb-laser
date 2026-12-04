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
for _k in [k for k in sys.modules if k in ("parts", "bom") or k.startswith("parts.")]:
    del sys.modules[_k]
import bom  # noqa: E402
from parts import fasteners, linear_motion, lsu, motors, profiles  # noqa: E402
from parts._util import moved, placed, poly_face  # noqa: E402

P = dict(
    # --- placa / área útil ---
    board_x=150.0, board_y=150.0, board_t=1.6,
    # --- mesa ---
    table_x=180.0, table_y=160.0, table_t=6.0,
    table_pos=None,           # Y do centro da mesa; None = meio do curso (anima o curso)
    travel_margin=10.0,       # curso = board_y + margem
    end_clear=2.0,            # folga nas pontas do curso (bloco x SK8, mesa x placa do motor)
    # --- estrutura 2020 (compacta) ---
    ext=20.0,
    frame_x=230.0,            # largura externa (X); comprimento (Y) é derivado do curso
    # --- guias: varões Ø8 + LM8UU + SK8 ---
    rod_x=75.0,               # ±X dos varões
    bearing_off=25.0,         # ±Y dos LM8UU em relação ao centro da mesa
    table_shift=0.0,          # mesa deslocada para trás em relação ao carro (LM8UU + porca);
                              # None = o necessário para a mesa nunca passar da frente da base
    blk_above=22.0,           # eixo do varão -> fundo da mesa (z 82: passa sobre SK8 e placa do motor)
    # --- fuso T8 / motor ---
    screw_z=None,             # altura do eixo do fuso; None = topo da travessa + 15 (centro do KP08)
    screw_pitch=2.0,          # passo do filete Tr8
    screw_starts=1,           # entradas: 1 -> Tr8x2 (avanço 2) · 4 -> Tr8x8 (avanço 8)
    screw_threaded=True,      # False = cilindro liso (gera mais rápido)
    nema_l=40.0, coupler_d=19.0, coupler_l=25.0,
    motor_inside=False,       # motor dentro do quadro (berço na travessa de trás) -> fuso mais curto
    kp08_outside=False,       # KP08 numa prateleira impressa na face da frente da travessa da frente
    nut_dy=None,              # castanha em relação ao carro (Y); None = o necessário p/ completar o curso
    # --- óptica / LSU (placeholder); linha de varredura no meio do curso ---
    scan_len=150.0,           # comprimento útil da linha
    lsu_x=220.0, lsu_y=130.0, lsu_z=45.0,   # LSU típica A4 (parts/lsu.py; medidas estimadas)
    lsu_exit=20.0,            # frente da LSU -> linha de saída do feixe (janela perto da frente)
    lsu_focus=80.0,           # distância fundo da LSU -> plano focal
    lsu_plate_t=6.0,          # chapa da LSU (alumínio 6 mm): também é a travessa do pórtico
    # --- ajuste de foco / nivelamento: berço da LSU sobre 3 pontos (M4 + mola) ---
    lsu_level=True,
    # --- referência: fim de curso Y (óptico) e registro da placa ---
    endstop=True,
    endstop_x=-35.5,          # X da chave óptica na travessa da frente (entre o KP08 e o SK8)
    registration=True,        # esquadro de canto + 2 pinos Ø3 no eixo X=0 (dupla face: vira em torno de Y)
    reg_pin_in=5.0,           # pinos: distância da borda da placa (frente/trás)
    carrier_t=4.0,            # berço (alumínio) onde a LSU é parafusada
    level_gap=10.0,           # vão nominal berço -> chapa (curso de foco ±level_range)
    level_range=5.0,
    portal_dy=55.0,           # centro das colunas atrás da linha de varredura; None = logo atrás da LSU (lsu_y/2 + 10)
    brace_back=False,         # mão francesa atrás das colunas (a da frente sempre existe)
    # --- mão francesa ---
    brace_type="print",       # mão francesa: "print" (esquadro impresso vazado) ou "2020" (perfil a 45°)
    brace_print_leg=70.0,     # cateto do esquadro impresso
    brace_base_leg=60.0,      # coluna -> longarina (só brace_type="2020")
    brace_fix="bolt",         # pontas da mão francesa: "bolt" (M5 passante), "print" (placa 45°) ou "both"
    gusset=40.0,              # esquadro impresso coluna -> chapa da LSU (cateto)
    gusset_front=50.0,        # esquadro frontal coluna -> chapa (rigidez em Y, contra o balanço)
    # --- reforços estruturais ---
    portal_shear=True,        # chapa de contraventamento atrás das colunas (trava o pórtico em X)
    shear_t=3.0,              # espessura da chapa (alumínio)
    shear_clear=8.0,          # folga entre o topo da placa (foco) e a borda de baixo da chapa
    column_bolt=True,         # M5x30 por baixo da longarina até o núcleo da coluna
    feet=True,                # 4 pés de borracha (isolam vibração; dão folga às cabeças M5)
    foot_h=10.0,
)

DOC_NAME = "main"
DOC_PATH = "/home/gustavo/apps/pcb-laser/cad/main.FCStd"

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
    fx = P["frame_x"]
    # comprimento derivado do curso: na frente o bloco do LM8UU encosta (com folga)
    # no SK8; atrás a borda da mesa para antes da placa do motor
    sk = linear_motion.SK8
    blk_len = 30.0
    travel = P["board_y"] + P["travel_margin"]
    sk_face = e / 2 + sk["T"] / 2
    tp_min = sk_face + P["end_clear"] + blk_len / 2 + P["bearing_off"]
    # travessas da base entre as longarinas, na mesma altura (z 0..20)
    top_cb = e
    sz = top_cb + 15.0 if P["screw_z"] is None else P["screw_z"]
    # atrás: se a mesa passa por cima da placa do motor (topo = sz + 26), quem
    # limita é o bloco do LM8UU contra o SK8, como na frente; senão, a borda da mesa
    z_tab = top_cb + sk["h"] + P["blk_above"]
    if z_tab > sz + 26.0 + 0.5:
        back = sk_face + P["end_clear"] + blk_len / 2 + P["bearing_off"]
    else:
        back = P["table_y"] / 2 + P["end_clear"]
    fy = float(math.ceil(tp_min + travel + back))
    tp_max = fy - back
    tp_min = tp_max - travel
    tc_mid = (tp_min + tp_max) / 2       # meio do curso do carro
    shift = P["table_shift"]
    if shift is None:
        shift = max(0.0, P["table_y"] / 2 - tp_min)
    sy = tc_mid + shift                  # linha de varredura no meio do curso da mesa
    xb = fx / 2 - e / 2                  # centro X das longarinas / colunas (±100)
    xin = fx / 2 - e                     # face interna das longarinas / colunas (±90)

    # ================= Estrutura: base em "H" deitado + pórtico =================
    B.group("G_Frame", "Estrutura 2020")
    # longarinas Y no chão (z 0..20)
    # (o Y do pórtico só sai mais abaixo; o furo do M5x30 da coluna é feito lá)
    for name, sgn in (("Frame_Y_L", -1), ("Frame_Y_R", 1)):
        B.add("G_Frame", name, moved(extrusion(fy, "Y"), sgn * xb - e / 2, 0, 0), COL["alu"])
    # travessas X sobre as longarinas, nas pontas (z 20..40) — recebem SK8 e KP08
    # travessas X entre as longarinas (z 0..20), de topo nas faces internas
    cb_len = fx - 2 * e
    for name, y0 in (("Frame_X_Front", 0.0), ("Frame_X_Back", fy - e)):
        B.add("G_Frame", name, moved(extrusion(cb_len, "X"), -cb_len / 2, y0, 0.0), COL["alu"])

    # ================= Mesa Y: varões Ø8 + LM8UU =================
    B.group("G_Stage", "Mesa Y")
    z_rod = top_cb + sk["h"]             # 40
    tp = tc_mid if P["table_pos"] is None else P["table_pos"]   # posição do carro
    tt = tp + shift                      # centro da mesa
    rod_len = fy
    blk_below = 10.0
    blk_above = P["blk_above"]
    z_table = z_rod + blk_above          # 62: acima dos SK8 (52,8) e da placa do motor (61)
    sk8 = linear_motion.sk8()
    brg = linear_motion.lm8uu()
    bo = P["bearing_off"]
    # um bloco por lado, abraçando os 2 LM8UU
    blk = linear_motion.lm8uu_block_print(blk_below, blk_above, length=2 * bo + blk_len, holes_y=(-bo, bo))
    for side, sx in (("L", -1), ("R", 1)):
        xr = sx * P["rod_x"]
        B.add("G_Stage", f"Rod_8mm_{side}", moved(linear_motion.smooth_rod(rod_len), xr, 0, z_rod), COL["steel"])
        for end, yc in (("F", e / 2), ("B", fy - e / 2)):
            B.add("G_Stage", f"SK8_{side}{end}", moved(sk8, xr, yc, top_cb), COL["alu"])
        for k, dy in enumerate((-P["bearing_off"], P["bearing_off"])):
            B.add("G_Stage", f"LM8UU_{side}{k}", moved(brg, xr, tp + dy, z_rod), COL["steel"])
        B.add("G_Stage", f"LM8UU_Block_{side}_print", moved(blk, xr, tp, z_rod), COL["print"])
    table = Part.makeBox(P["table_x"], P["table_y"], P["table_t"],
                         V(-P["table_x"] / 2, tt - P["table_y"] / 2, z_table))
    for sx in (-1, 1):                   # furos M3 dos blocos
        for dy in (-P["bearing_off"], P["bearing_off"]):
            for bx in (-9.5, 9.5):
                table = table.cut(Part.makeCylinder(1.7, P["table_t"], V(sx * P["rod_x"] + bx, tp + dy, z_table)))
    z_board = z_table + P["table_t"]
    bx2, by2 = P["board_x"] / 2, P["board_y"] / 2
    board = Part.makeBox(P["board_x"], P["board_y"], P["board_t"], V(-bx2, tt - by2, z_board))
    reg_parts = []
    if P["registration"]:
        # pinos Ø3 em X=0, perto da frente e de trás: a placa virada em torno de Y cai nos mesmos furos
        pins = []
        for yy in (tt - by2 + P["reg_pin_in"], tt + by2 - P["reg_pin_in"]):
            table = table.cut(Part.makeCylinder(1.5, P["table_t"], V(0, yy, z_table)))
            board = board.cut(Part.makeCylinder(1.5, P["board_t"], V(0, yy, z_board)))
            pins.append(Part.makeCylinder(1.5, P["table_t"] + P["board_t"] - 0.2, V(0, yy, z_table)))
        # esquadro de canto (frente-esquerda), mais baixo que a placa: não faz sombra
        fh, fw, fl = P["board_t"] - 0.2, 5.0, 60.0
        x0, y0 = -bx2 - fw, tt - by2 - fw
        fence = Part.makeBox(fl + fw, fw, fh, V(x0, y0, z_board)).fuse(
            Part.makeBox(fw, fl + fw, fh, V(x0, y0, z_board))).removeSplitter()
        for hx, hy in ((x0 + fw + fl - 10, y0 + fw / 2), (x0 + fw / 2, y0 + fw + fl - 10)):
            fence = fence.cut(Part.makeCylinder(1.6, fh, V(hx, hy, z_board)))
            table = table.cut(Part.makeCylinder(1.25, P["table_t"], V(hx, hy, z_table)))   # macho M3
        reg_parts = [("Reg_Pins_x2", Part.makeCompound(pins), COL["steel"]),
                     ("Reg_Fence_print", fence, COL["print"])]
    flag, es_fix = None, None
    if P["endstop"]:
        # bandeira sob a mesa: no início do curso fica dentro da fenda da chave
        ex, ys = P["endstop_x"], e / 2
        fy0 = ys + (tp - tp_min) - 10.0
        z_sl = top_cb + 8.0               # fundo da fenda: suporte 8 mm + 4 de base do sensor
        flag = Part.makeBox(1.5, 20.0, z_table - (z_sl + 6.0), V(ex - 0.75, fy0, z_sl + 6.0))
        flag = flag.fuse(Part.makeBox(14.0, 20.0, 3.0, V(ex - 7.0, fy0, z_table - 3.0))).removeSplitter()
        flag = flag.cut(Part.makeCylinder(1.6, 3.0, V(ex + 4.0, fy0 + 10.0, z_table - 3.0)))
        table = table.cut(Part.makeCylinder(1.25, P["table_t"], V(ex + 4.0, fy0 + 10.0, z_table)))  # macho M3
    B.add("G_Stage", "Table", table, COL["table"])
    B.add("G_Stage", "PCB_Board", board, COL["pcb"])
    for nm, shp, col in reg_parts:
        B.add("G_Stage", nm, shp, col)
    if flag is not None:
        B.add("G_Stage", "Endstop_Flag_print", flag, COL["print"])
        # suporte impresso na travessa da frente (M5 + porca T) + chave óptica de fenda (3 mm)
        mnt = Part.makeBox(24.0, e, 8.0, V(ex - 17.5, 0.0, top_cb))
        mnt = mnt.cut(Part.makeCylinder(2.75, 8.0, V(ex - 12.0, e / 2, top_cb)))
        B.add("G_Stage", "Endstop_Mount_print", mnt, COL["print"])
        zs = top_cb + 8.0
        sen = Part.makeBox(13.0, 12.0, 11.0, V(ex - 6.5, ys - 6.0, zs))
        sen = sen.cut(Part.makeBox(3.0, 12.0, 7.0, V(ex - 1.5, ys - 6.0, zs + 4.0)))
        B.add("G_Stage", "Endstop_Y", sen, COL["black"])
        scr, tn = fasteners.slot_screw(V(ex - 12.0, e / 2, top_cb), V(0, 0, 1), V(1, 0, 0), 10.0, "iso7380", 8.0)
        es_fix = (scr, tn)
    z_focus = z_board + P["board_t"]

    # --- motor: atrás da travessa (fora) ou dentro do quadro (berço impresso) ---
    plate_t = 5.0
    cr_t = 5.0                           # berço: paredes / aba na travessa de trás
    if P["motor_inside"]:
        # corpo do motor entre a placa e a aba traseira do berço; eixo aponta p/ frente
        ym = fy - e - cr_t - 1.0 - P["nema_l"] - plate_t
    else:
        ym = fy                          # placa na face traseira da travessa
    shaft_tip = ym + plate_t - 24.0
    coupler_y0 = shaft_tip - P["coupler_l"] / 2

    # --- fuso Tr8, porca, suporte da porca ---
    # KP08 por fora: prateleira de 5 mm na face da travessa, 1 mm de folga
    screw_y0 = -5.0 - 1.0 - 13.0 - 3.0 if P["kp08_outside"] else 0.0
    screw_y1 = shaft_tip - 0.5
    sc_core, sc_thr = linear_motion.t8_screw(screw_y1 - screw_y0, P["screw_pitch"],
                                             int(P["screw_starts"]), P["screw_threaded"])
    B.add("G_Stage", "LeadScrew_Tr8_core", moved(sc_core, 0, screw_y0, sz), COL["steel"])
    if sc_thr.Solids:
        B.add("G_Stage", "LeadScrew_Tr8_thread", moved(sc_thr, 0, screw_y0, sz), COL["steel"])
    br_t = 16.0
    # castanha deslocada p/ frente do carro: no fim do curso para antes do acoplador
    nut_dy = P["nut_dy"]
    if nut_dy is None:
        nut_dy = min(0.0, coupler_y0 - P["end_clear"] - br_t / 2 - tp_max)
    br_y0 = tp + nut_dy - br_t / 2
    B.add("G_Stage", "Nut_T8", moved(linear_motion.t8_flange_nut(), 0, br_y0, sz), COL["copper"])
    bracket = Part.makeBox(32, br_t, z_table - (sz - 14), V(-16, br_y0, sz - 14))
    bracket = bracket.cut(Part.makeCylinder(5.3, br_t, V(0, br_y0, sz), V(0, 1, 0)))
    for k in range(4):
        a = math.radians(45 + 90 * k)
        bracket = bracket.cut(Part.makeCylinder(1.4, 10, V(8 * math.cos(a), br_y0, sz + 8 * math.sin(a)), V(0, 1, 0)))
    B.add("G_Stage", "NutBracket_print", bracket, COL["print"])

    plate_h = sz + 26.0
    plate = Part.makeBox(60, plate_t, plate_h, V(-30, ym, 0.0))
    plate = plate.cut(Part.makeCylinder(11.5, plate_t, V(0, ym, sz), V(0, 1, 0)))
    for sx in (-1, 1):
        for szz in (-1, 1):
            plate = plate.cut(Part.makeCylinder(1.7, plate_t, V(sx * 15.5, ym, sz + szz * 15.5), V(0, 1, 0)))
    if P["motor_inside"]:
        # berço em U: placa do motor + 2 paredes laterais + aba na face da travessa de trás
        yb = fy - e - cr_t
        for sx in (-1, 1):
            plate = plate.fuse(Part.makeBox(cr_t, yb - ym, plate_h, V(sx * 24.5 - cr_t / 2, ym, 0.0)))
        tab = Part.makeBox(60, cr_t, e, V(-30, yb, 0.0))
        for sx in (-1, 1):
            tab = tab.cut(Part.makeCylinder(2.7, cr_t, V(sx * 22, yb, e / 2), V(0, 1, 0)))
        plate = plate.fuse(tab).removeSplitter()
    else:
        for sx in (-1, 1):
            plate = plate.cut(Part.makeCylinder(2.7, plate_t, V(sx * 22, fy, e / 2), V(0, 1, 0)))
    B.add("G_Stage", "MotorPlate", plate, COL["print"])
    m_body, m_shaft = motors.nema17(P["nema_l"])
    for shp, nm, col in ((m_body, "NEMA17_Y", COL["black"]), (m_shaft, "NEMA17_Y_Shaft", COL["alu"])):
        s = shp.copy()
        s.rotate(V(0, 0, 0), V(1, 0, 0), 90)       # +Z -> -Y
        s.translate(V(0, ym + plate_t, sz))
        B.add("G_Stage", nm, s, col)
    B.add("G_Stage", "Coupler_5x8", moved(linear_motion.coupler_5x8(P["coupler_l"], P["coupler_d"]),
                                           0, coupler_y0, sz), COL["alu"])

    # --- mancal KP08 direto sobre a travessa da frente ---
    kp_h, kp_b = linear_motion.kp08()
    kp_y = e / 2
    if P["kp08_outside"]:
        sh_t = 5.0                       # prateleira: parede na face da travessa + piso sob o KP08
        kp_y = -sh_t - 1.0 - 6.5
        shelf = Part.makeBox(64, sh_t, top_cb, V(-32, -sh_t, 0.0))
        for sx in (-1, 1):
            shelf = shelf.cut(Part.makeCylinder(2.7, sh_t, V(sx * 22, -sh_t, e / 2), V(0, 1, 0)))
        floor = Part.makeBox(64, 8 - kp_y, sh_t, V(-32, kp_y - 8, sz - 15 - sh_t))
        for sx in (-1, 1):
            floor = floor.cut(Part.makeCylinder(2.7, sh_t, V(sx * 21, kp_y, sz - 15 - sh_t)))
        shelf = shelf.fuse(floor).removeSplitter()
        B.add("G_Stage", "KP08_Shelf_print", shelf, COL["print"])
    B.add("G_Stage", "KP08_Housing", moved(kp_h, 0, kp_y, sz), COL["zinc"])
    B.add("G_Stage", "KP08_Bearing", moved(kp_b, 0, kp_y, sz), COL["steel"])
    shim_h = (sz - 15.0) - top_cb
    if shim_h > 0.01 and not P["kp08_outside"]:
        B.box("G_Stage", "KP08_Shim_print", -32, kp_y - 8, top_cb, 64, 16, shim_h, COL["print"])

    # ================= Pórtico: 2 colunas + chapa da LSU como travessa =================
    z_lsu = z_focus + P["lsu_focus"]
    lev_h = P["carrier_t"] + P["level_gap"] if P["lsu_level"] else 0.0
    z_plate = z_lsu - lev_h - P["lsu_plate_t"]
    up_len = z_plate - e                 # coluna: de cima da longarina até a chapa
    pdy = P["lsu_y"] / 2 + e / 2 if P["portal_dy"] is None else P["portal_dy"]
    yp = sy + pdy                        # centro Y do pórtico (LSU em balanço à frente)
    # não passar da cantoneira da travessa de trás (2 pernas de 20 entre coluna e travessa)
    # a cantoneira de trás da coluna não pode passar da travessa de trás
    yp = min(yp, fy - e - fasteners.BRACKET_2020["leg"] - e / 2 - 0.5)
    for name, sgn in (("Upright_L", -1), ("Upright_R", 1)):
        B.add("G_Frame", name, moved(extrusion(up_len, "Z"), sgn * xb - e / 2, yp - e / 2, e), COL["alu"])
    col_bolts = []
    if P["column_bolt"]:
        # por baixo, atravessando a longarina (furo Ø5,5) até o núcleo da coluna (macho M5)
        for sgn in (-1, 1):
            sc = fasteners.din912_m5(30.0)
            col_bolts.append(placed(sc, V(sgn * xb, yp, 0.0), V(-1, 0, 0), V(0, 1, 0), V(0, 0, -1)))
            lon = doc.getObject("Frame_Y_L" if sgn < 0 else "Frame_Y_R")
            lon.Shape = lon.Shape.cut(Part.makeCylinder(2.75, e, V(sgn * xb, yp, 0.0)))
    if P["feet"]:
        fh = P["foot_h"]
        for sgn in (-1, 1):
            for tag, yf_ in (("F", 15.0), ("B", fy - 15.0)):
                B.add("G_Frame", f"Foot_{'L' if sgn < 0 else 'R'}{tag}",
                      Part.makeCylinder(10.0, fh, V(sgn * xb, yf_, -fh)), COL["black"])

    B.group("G_Brace", "Mãos francesas e esquadros")
    gus_pts = []
    lb, g = P["brace_base_leg"], P["gusset"]
    fix = P["brace_fix"]
    bolt_scr, bolt_nut, plate_pts = [], [], []
    for sgn, side in ((-1, "L"), (1, "R")):
        x = sgn * xb
        s_out = V(sgn, 0, 0)                 # face lateral externa (placas impressas)
        top_pl = []
        braces = [("F", V(x, yp - e / 2, e), V(0, -1, 0))]
        if P["brace_back"]:
            braces.append(("B", V(x, yp + e / 2, e), V(0, 1, 0)))
        for tag, C, a in braces:
            up = V(0, 0, 1)
            if P["brace_type"] == "print":
                gs = fasteners.printed_gusset(C, a, up, P["brace_print_leg"])
                B.add("G_Brace", f"Brace_Print_{side}{tag}", gs["shape"], COL["print"])
                gus_pts += gs["screws"]
                continue
            br = profiles.brace_2020(C, a, up, lb)
            if fix in ("bolt", "both"):
                # ponta na longarina (normal +Z, rasgo em a) e na coluna (normal a, rasgo em Z)
                for E, nrm, sd in ((C + a * lb, up, a), (C + up * lb, a, up)):
                    f = fasteners.brace_end_bolt(E, nrm, sd)
                    br = br.cut(f["cut"])
                    bolt_scr.append(f["screw"])
                    bolt_nut.append(f["tnut"])
            B.add("G_Brace", f"Brace_Base_{side}{tag}", br, COL["alu"])
            if fix in ("print", "both"):
                p_lon, p_col = fasteners.brace_plates(C, a, up, lb, s_out)
                B.add("G_Brace", f"BracePlate_{side}{tag}_print", p_lon["plate"], COL["print"])
                top_pl.append(p_col)
                for o, sd in p_lon["screws"]:
                    plate_pts.append((o, s_out, sd))
        if top_pl:
            # as duas placas da coluna caem na mesma face: viram uma peça só
            sh = top_pl[0]["plate"]
            for tp_ in top_pl[1:]:
                sh = sh.fuse(tp_["plate"]).removeSplitter()
            B.add("G_Brace", f"BracePlate_{side}Top_print", sh, COL["print"])
            for tp_ in top_pl:
                for o, sd in tp_["screws"]:
                    if all((o - q[0]).Length > 0.1 for q in plate_pts):
                        plate_pts.append((o, s_out, sd))
        # esquadro impresso na face interna da coluna, sob a chapa (rigidez em X)
        xi = sgn * xin
        tri = poly_face([(xi, yp - e / 2, z_plate), (xi - sgn * g, yp - e / 2, z_plate),
                         (xi, yp - e / 2, z_plate - g)])
        gu = tri.extrude(V(0, e, 0))
        gu = gu.cut(Part.makeCylinder(2.75, g, V(xi - sgn * g, yp, z_plate - 12), V(sgn, 0, 0)))  # M5 -> coluna
        gu = gu.cut(Part.makeCylinder(2.75, g, V(xi - sgn * 12, yp, z_plate - g)))            # M5 -> chapa
        B.add("G_Brace", f"Gusset_Top_{side}_print", gu, COL["print"])
        # esquadro impresso na face frontal da coluna, sob a chapa (rigidez em Y)
        xa = sgn * xin
        yf = yp - e / 2
        # não pode descer até a mão francesa da base (topo em e + perna)
        top_brace = e + (P["brace_print_leg"] if P["brace_type"] == "print" else P["brace_base_leg"])
        gfr = min(P["gusset_front"], z_plate - top_brace - 1.0)
        trf = poly_face([(xa, yf, z_plate), (xa, yf - gfr, z_plate), (xa, yf, z_plate - gfr)])
        gf = trf.extrude(V(sgn * e, 0, 0))
        xc = sgn * (xin + e / 2)
        gf = gf.cut(Part.makeCylinder(2.75, gfr, V(xc, yf - gfr, z_plate - 12), V(0, 1, 0)))  # M5 -> coluna
        gf = gf.cut(Part.makeCylinder(2.75, gfr, V(xc, yf - 12, z_plate - gfr)))            # M5 -> chapa
        B.add("G_Brace", f"Gusset_Front_{side}_print", gf, COL["print"])

    # chapa de contraventamento: fecha o retângulo coluna-coluna-chapa da LSU, acima da mesa
    shear_pts = []
    if P["portal_shear"]:
        st = P["shear_t"]
        zs0 = z_focus + P["shear_clear"]
        yb_ = yp + e / 2
        sp = Part.makeBox(fx, st, z_plate - zs0, V(-fx / 2, yb_, zs0))
        hz = [zs0 + 10, (zs0 + z_plate) / 2, z_plate - 10]
        for sgn in (-1, 1):
            for zz in hz:
                sp = sp.cut(Part.makeCylinder(2.75, st, V(sgn * xb, yb_, zz), V(0, 1, 0)))
                shear_pts.append((V(sgn * xb, yb_, zz), V(0, 1, 0), V(0, 0, 1)))
        # janela central (passa cabos; a rigidez vem da alma junto às colunas)
        wx, wz = fx - 2 * e - 40, (z_plate - zs0) - 30
        if wx > 20 and wz > 10:
            sp = sp.cut(Part.makeBox(wx, st, wz, V(-wx / 2, yb_, zs0 + 15)))
        B.add("G_Brace", "Portal_ShearPanel", sp, COL["table"])

    # ================= Óptica =================
    B.group("G_Optics", "Óptica (LSU típica)")
    ly0 = sy - P["lsu_exit"]            # frente da LSU (a janela fica perto da frente)
    ly1 = ly0 + P["lsu_y"]
    plate_y0 = ly0
    plate_y1 = max(ly1, yp + e / 2 + 10)
    lp = Part.makeBox(P["lsu_x"] + 20, plate_y1 - plate_y0, P["lsu_plate_t"],
                      V(-(P["lsu_x"] + 20) / 2, plate_y0, z_plate))
    lp = lp.cut(Part.makeBox(P["scan_len"] + 20, 10, P["lsu_plate_t"],
                             V(-(P["scan_len"] + 20) / 2, sy - 5, z_plate)))      # janela do feixe
    for sgn in (-1, 1):
        # M5 no núcleo da coluna (furo central 4,2 com macho M5) e no esquadro
        lp = lp.cut(Part.makeCylinder(2.75, P["lsu_plate_t"], V(sgn * xb, yp, z_plate)))
        lp = lp.cut(Part.makeCylinder(2.75, P["lsu_plate_t"], V(sgn * (xin - 12), yp, z_plate)))
    lev_pts = []
    if P["lsu_level"]:
        # 3 pontos: 2 na frente, perto da linha (rolagem em X = foco ao longo da linha)
        # + 1 atrás, no centro (inclinação em Y)
        hx = P["lsu_x"] / 2 - 12
        lev_pts = [V(-hx, ly0 + 10, 0), V(hx, ly0 + 10, 0), V(0, ly1 - 25, 0)]   # atrás da chapa de contraventamento
        for q in lev_pts:
            lp = lp.cut(Part.makeCylinder(2.25, P["lsu_plate_t"], V(q.x, q.y, z_plate)))
    B.add("G_Optics", "LSU_Plate", lp, COL["table"])
    if P["lsu_level"]:
        ct, gap = P["carrier_t"], P["level_gap"]
        zc = z_lsu - ct                  # berço: a LSU assenta em cima (foco medido do fundo da LSU)
        z_pt = z_plate + P["lsu_plate_t"]
        car = Part.makeBox(P["lsu_x"], P["lsu_y"], ct, V(-P["lsu_x"] / 2, ly0, zc))
        car = car.cut(Part.makeBox(P["scan_len"] + 20, 10, ct, V(-(P["scan_len"] + 20) / 2, sy - 5, zc)))
        scr, spr, knb = [], [], []
        for q in lev_pts:
            # M4 escareado (DIN 7991) rente ao topo do berço, desce pela chapa
            car = car.cut(Part.makeCone(2.2, 4.2, 2.0, V(q.x, q.y, zc + ct - 2.0)))
            car = car.cut(Part.makeCylinder(2.2, ct, V(q.x, q.y, zc)))
            L = 35.0
            sh = Part.makeCylinder(2.0, L - 2.0, V(q.x, q.y, zc + ct - L))
            sh = sh.fuse(Part.makeCone(2.0, 4.0, 2.0, V(q.x, q.y, zc + ct - 2.0)))
            scr.append(sh)
            # mola de compressão Ø8 entre a chapa e o berço
            spr.append(Part.makeCylinder(4.0, gap, V(q.x, q.y, z_pt)).cut(
                Part.makeCylinder(3.0, gap, V(q.x, q.y, z_pt))))
            # porca serrilhada (ajuste por baixo) + contra-porca
            kn = Part.makeCylinder(6.0, 6.0, V(q.x, q.y, z_plate - 6.0))
            kn = kn.fuse(Part.makeCylinder(3.5, 3.2, V(q.x, q.y, z_plate - 9.2)))
            knb.append(kn.cut(Part.makeCylinder(2.0, 9.2, V(q.x, q.y, z_plate - 9.2))))
        B.add("G_Optics", "LSU_Carrier", car, COL["alu"])
        B.add("G_Optics", f"Level_Screws_M4x35_x{len(scr)}", Part.makeCompound(scr), COL["black"])
        B.add("G_Optics", f"Level_Springs_x{len(spr)}", Part.makeCompound(spr), COL["zinc"])
        B.add("G_Optics", f"Level_Knobs_M4_x{len(knb)}", Part.makeCompound(knb), COL["black"])
    lparts, linfo = lsu.lsu_parts(P["scan_len"], P["lsu_focus"],
                                  dict(width=P["lsu_x"], depth=P["lsu_y"], height=P["lsu_z"], exit=P["lsu_exit"]))
    lcol = dict(lsu_body=(0.22, 0.22, 0.24), steel=COL["steel"], glass=(0.55, 0.80, 0.95),
                mirror=(0.85, 0.88, 0.92), pcb=COL["pcb"], black=COL["black"], alu=COL["alu"], beam=COL["beam"])
    for nm, shp, ck, tr in lparts:
        B.add("G_Optics", nm, moved(shp, 0, sy, z_lsu), lcol[ck], transp=tr)
    if P["lsu_level"]:
        # LSU presa ao berço por baixo: 3 M3 nos ressaltos da carcaça
        c = doc.getObject("LSU_Carrier")
        sh_ = c.Shape
        for bx, by in linfo["bosses"]:
            sh_ = sh_.cut(Part.makeCylinder(1.7, P["carrier_t"], V(bx, sy + by, z_lsu - P["carrier_t"])))
        c.Shape = sh_
    # leque vertical: do espelho dobrador (meia-largura hw) até a linha no plano focal
    half = P["scan_len"] / 2
    hw = linfo["hw_mirror"]
    zb = z_lsu + linfo["beam_z"]
    fan = poly_face([(-hw, sy - 0.3, zb), (hw, sy - 0.3, zb), (half, sy - 0.3, z_focus), (-half, sy - 0.3, z_focus)])
    B.add("G_Optics", "Beam_Fan", fan.extrude(V(0, 0.6, 0)), COL["beam"], transp=60)
    B.box("G_Optics", "Scan_Line", -half, sy - 0.3, z_focus, P["scan_len"], 0.6, 0.2, COL["beam"])

    # ================= Fixações: cantoneiras + M5 + porcas T =================
    J = JointCollector()
    for sgn in (-1, 1):
        x = sgn * xb
        # travessas sobre as longarinas (lado interno da travessa)
        # travessas de topo na face interna das longarinas: cantoneira no canto interno,
        # em pé (largura ao longo de Z); + M5 de topo na ponta da travessa (só no BOM)
        J.add((sgn * xin, e, e / 2), (-sgn, 0, 0), Y_, "y", "z")
        J.add((sgn * xin, fy - e, e / 2), (-sgn, 0, 0), neg(Y_), "y", "z")
        # colunas sobre as longarinas (frente e trás, por dentro das mãos francesas)
        # cantoneira coluna->longarina só onde não há esquadro impresso no mesmo canto
        if P["brace_type"] != "print":
            J.add((x, yp - e / 2, e), neg(Y_), Z_, "y", "z")
        if P["brace_type"] != "print" or not P["brace_back"]:
            J.add((x, yp + e / 2, e), Y_, Z_, "y", "z")

    B.group("G_Fix", "Fixações (cantoneiras, M5, porcas T)")
    for i, s in enumerate(J.brackets):
        B.add("G_Fix", f"Bracket_2020_{i:02d}", s, COL["zinc"])
    B.add("G_Fix", f"Screws_ISO7380_M5x8_x{len(J.screws)}", Part.makeCompound(J.screws), COL["black"])
    B.add("G_Fix", f"TNuts_M5_slot6_x{len(J.tnuts)}", Part.makeCompound(J.tnuts), COL["steel"])
    if bolt_scr:
        B.add("G_Fix", f"Screws_DIN912_M5x16_brace_x{len(bolt_scr)}", Part.makeCompound(bolt_scr), COL["black"])
        B.add("G_Fix", f"TNuts_M5_brace_x{len(bolt_nut)}", Part.makeCompound(bolt_nut), COL["steel"])
    if gus_pts:
        kg = fasteners.PRINTED_GUSSET
        sn = [fasteners.slot_screw(o, n, sd, kg["screw_len"], "iso7380", kg["t"]) for o, n, sd in gus_pts]
        B.add("G_Fix", f"Screws_ISO7380_M5x10_gusset_x{len(sn)}", Part.makeCompound([a for a, _ in sn]), COL["black"])
        B.add("G_Fix", f"TNuts_M5_gusset_x{len(sn)}", Part.makeCompound([b for _, b in sn]), COL["steel"])
    if shear_pts:
        sn = [fasteners.slot_screw(o, n, sd, 8.0, "iso7380", P["shear_t"]) for o, n, sd in shear_pts]
        B.add("G_Fix", f"Screws_ISO7380_M5x8_shear_x{len(sn)}", Part.makeCompound([a for a, _ in sn]), COL["black"])
        B.add("G_Fix", f"TNuts_M5_shear_x{len(sn)}", Part.makeCompound([b for _, b in sn]), COL["steel"])
    if es_fix:
        B.add("G_Fix", "Screw_ISO7380_M5x10_endstop", Part.makeCompound([es_fix[0]]), COL["black"])
        B.add("G_Fix", "TNut_M5_endstop", Part.makeCompound([es_fix[1]]), COL["steel"])
    if col_bolts:
        B.add("G_Fix", f"Screws_DIN912_M5x30_column_x{len(col_bolts)}", Part.makeCompound(col_bolts), COL["black"])
    if plate_pts:
        kp = fasteners.BRACE_PLATE
        sn = [fasteners.slot_screw(o, n, sd, kp["screw_len"], "iso7380", kp["t"]) for o, n, sd in plate_pts]
        B.add("G_Fix", f"Screws_ISO7380_M5x10_plate_x{len(sn)}", Part.makeCompound([a for a, _ in sn]), COL["black"])
        B.add("G_Fix", f"TNuts_M5_plate_x{len(sn)}", Part.makeCompound([b for _, b in sn]), COL["steel"])

    # ================= Conjunto móvel (arrastável) =================
    # Peças que andam com a mesa ficam num App::Part: selecione "Mesa móvel" e use
    # Editar > Transformar (seta verde = Y). Placement.Base.y = deslocamento a partir de
    # table_pos; o curso válido fica nas propriedades CursoMin/CursoMax.
    mov = doc.addObject("App::Part", "Mesa_Movel")
    mov.Label = "Mesa móvel (arraste em Y)"
    B.groups["G_Stage"].addObject(mov)
    for o in list(B.groups["G_Stage"].Group):
        if o.Name.startswith(("LM8UU_", "Table", "PCB_Board", "Nut_T8", "NutBracket", "Reg_", "Endstop_Flag")):
            B.groups["G_Stage"].removeObject(o)
            mov.addObject(o)
    for prop, val in (("CursoMin", tp_min - tp), ("CursoMax", tp_max - tp)):
        mov.addProperty("App::PropertyFloat", prop, "Curso", "deslocamento Y válido (mm)")
        setattr(mov, prop, val)

    # ================= BOM =================
    # peças modeladas: cad/bom.py classifica por nome; aqui só o que não está no modelo
    # uma peça de compra por linha; o mesmo item em várias linhas é somado nos totais
    n_sk8, n_kp08, n_mplate, n_gus = 4 * 2, 2, 2, 2
    n_m5 = n_sk8 + n_kp08 + n_mplate + n_gus
    kp_lbl = "prateleira do KP08" if P["kp08_outside"] else "KP08"
    m5_use = f"SK8 ({n_sk8}), {kp_lbl} ({n_kp08}), placa do motor ({n_mplate}), esquadros -> coluna ({n_gus})"
    bom.write_extras(doc, [
        ("Parafuso M5x10 DIN 912", "Fixação", "", n_m5, m5_use),
        ("Porca T M5 rasgo 6", "Fixação", "", n_m5, m5_use),
        ("Parafuso M5x16 DIN 912", "Fixação", "", 2, "chapa da LSU -> núcleo da coluna (macho M5)"),
        ("Parafuso M5x16 DIN 912", "Fixação", "", 2, "chapa da LSU -> esquadro"),
        ("Porca M5", "Fixação", "", 2, "chapa da LSU -> esquadro"),
    ] + ([("Porca M4 autotravante", "Fixação", "", 3, "contra-porca do ajuste de foco")]
         if P["lsu_level"] else []) + [
    ] + ([
        ("Parafuso M5x12 DIN 912", "Fixação", "", 2, "KP08 -> prateleira"),
        ("Porca M5", "Fixação", "", 2, "KP08 -> prateleira"),
    ] if P["kp08_outside"] else []) + [
        ("Parafuso M5x30 DIN 912", "Fixação", "", 4,
         "longarina -> ponta da travessa (macho M5 no núcleo; furo de acesso Ø10 na face externa)"),
        ("Parafuso M3x12 DIN 912", "Fixação", "", 8, "blocos LM8UU -> mesa"),
        ("Porca M3", "Fixação", "", 8, "blocos LM8UU -> mesa"),
        ("Parafuso M3x16 DIN 912", "Fixação", "", 4, "porca T8 -> suporte"),
        ("Porca M3", "Fixação", "", 4, "porca T8 -> suporte"),
        ("Parafuso M3x8 DIN 912", "Fixação", "", 4, "NEMA17 -> placa"),
    ] + ([("Parafuso M3x8 DIN 912", "Fixação", "", 1, "bandeira do fim de curso -> mesa (macho M3)")]
         if P["endstop"] else []) + ([("Parafuso M3x6 DIN 7991 (escareado)", "Fixação", "", 2,
                                       "esquadro de registro -> mesa (macho M3)")]
                                      if P["registration"] else []) + [
    ] + ([("Arruela M5", "Fixação", "", 2, "cabeça do M5x30 sob a longarina (vence o rasgo)")]
         if P["column_bolt"] else []) + ([("Porca T M5 rasgo 6", "Fixação", "", 4, "pés de borracha")]
                                          if P["feet"] else []) + [
    ])

    # ================= Parâmetros =================
    sh = doc.addObject("Spreadsheet::Sheet", "Params")
    derived = dict(frame_y=fy, scan_y=sy, table_shift=shift, z_focus=z_focus, z_lsu_bottom=z_lsu, upright_len=up_len,
                   rod_len=rod_len, travel_min=tp_min, travel_max=tp_max)
    sh.set("A1", "Parâmetro"); sh.set("B1", "Valor (mm)")
    for row, (k, v) in enumerate(list(P.items()) + [("--derivados--", "")] + list(derived.items()), start=2):
        sh.set(f"A{row}", str(k))
        if v in ("", None):
            sh.set(f"B{row}", "")
        elif isinstance(v, str):
            sh.set(f"B{row}", "'" + v)
        else:
            sh.set(f"B{row}", str(round(v, 2)))

    doc.recompute()
    bom.update(doc)
    doc.saveAs(DOC_PATH)
    if App.GuiUp:
        import FreeCADGui as Gui
        Gui.SendMsgToActiveView("ViewFit")
    print("base %.0fx%.0f  scan_y=%.0f  z_focus=%.1f  z_lsu=%.1f  coluna=%.1f  curso=%.0f..%.0f" % (
        fx, fy, sy, z_focus, z_lsu, up_len, tp_min, tp_max))
    return doc

build()
