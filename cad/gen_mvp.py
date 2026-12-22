"""Gerador da v2 (MVP) do PCB Laser: simples, barata e compacta.

Uso dentro do FreeCAD (console Python ou via MCP):
    __file__ = "<repo>/cad/gen_mvp.py"; exec(open(__file__).read())

Documento: cad/mvp.FCStd (a v1 está no git: cad/versions/v1/ até o commit c4d5ff2).
Depois de gerar, confira com cad/checks.py (ou cad/checar.sh --gerar, sem interface).

Conceito:
    - Só 2 perfis 2020 (longarinas). Nada de travessas: duas CABECEIRAS impressas
      amarram as longarinas e seguram os varões; a da frente leva o 608 do fuso e o
      fim de curso; a de trás leva o motor (acoplador dentro dela).
    - Mesa em varões Ø8 + 1 LM8LUU (longo) por lado.
    - Fuso Tr8 + NEMA17 atrás.
    - LSU: miolo óptico da Brother LU7176001 (MFC-8890DW) numa caixa impressa compacta
      (LSU_Case_print + tampa plana, 150 mm úteis), foco a ~18 mm da janela -> fica BAIXA.
      Chapa de alumínio 3 mm (berço) sobre 4 pilares impressos nas longarinas; 6 colunas
      impressas (uma por orelha) seguram a LSU inclinada 5° (como na impressora), e o
      feixe sai na vertical.
    - Foco por calços entre as orelhas e as colunas (sem molas).

Eixos: X = varredura, Y = curso da mesa (frente = 0), Z = para cima.
"""
import math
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


_CAD_DIR = os.path.join(_pcb_raiz(), "cad")
if _CAD_DIR not in sys.path:
    sys.path.insert(0, _CAD_DIR)
if "ponte" in sys.modules:
    sys.modules["ponte"].encerrar()
for _k in [k for k in sys.modules if k in ("parts", "ponte", "bom", "mvp_params") or k.startswith("parts.")]:
    del sys.modules[_k]
import bom  # noqa: E402
from ponte import modulo  # noqa: E402
from parts._util import moved, poly_face  # noqa: E402

# peças em build123d (cad/b123d/), trazidas para o FreeCAD pela ponte
(apoios_opticos, base_optica, beam_monitor, berco, cabeceira, espelho_fundo, fasteners, focus_pointer, linear_motion, lsu_brother, mesa, motors,
 pe_perfil, profiles, rotor_laser) = map(modulo, (
     "apoios_opticos", "base_optica", "beam_monitor", "berco", "cabeceira", "espelho_fundo", "fasteners", "focus_pointer", "linear_motion",
     "lsu_brother", "mesa", "motors", "pe_perfil", "profiles", "rotor_laser"))

from mvp_params import P, derivadas  # noqa: E402  (parâmetros: edite em cad/mvp_params.py)

DOC_NAME = "mvp"
# PCB_OUT=<pasta>: grava modelo e BOM lá (ciclo do agente/make, sem tocar no mvp.FCStd oficial)
_OUT = os.environ.get("PCB_OUT")
DOC_PATH = os.path.join(_OUT or _CAD_DIR, "mvp.FCStd")
BOM_PATHS = dict(csv_path=os.path.join(_OUT or os.path.join(_CAD_DIR, "gerados"), "bom_v2.csv"),
                 totals_path=os.path.join(_OUT or os.path.join(_CAD_DIR, "gerados"), "bom_v2_totais.csv"),
                 md_path=os.path.join(_OUT or os.path.join(os.path.dirname(_CAD_DIR), "docs"), "bom_v2.md"),
                 title="v2 MVP", source="cad/mvp.FCStd")

COL = dict(
    alu=(0.75, 0.77, 0.80), steel=(0.35, 0.37, 0.40), black=(0.12, 0.12, 0.12),
    pcb=(0.10, 0.45, 0.20), copper=(0.80, 0.50, 0.25), beam=(0.55, 0.20, 0.95),
    print=(0.10, 0.35, 0.80), print2=(0.20, 0.55, 0.85), table=(0.55, 0.58, 0.62),
    zinc=(0.60, 0.62, 0.58),
)
V = App.Vector


def get_doc():
    try:
        doc = App.getDocument(DOC_NAME)
    except Exception:
        doc = App.openDocument(DOC_PATH) if os.path.exists(DOC_PATH) else App.newDocument(DOC_NAME)
    for o in list(doc.Objects):
        try:
            doc.removeObject(o.Name)
        except Exception:
            pass
    return doc


class Builder:
    def __init__(self, doc):
        self.doc, self.groups = doc, {}

    def group(self, name, label, parent=None):
        g = self.doc.addObject("App::DocumentObjectGroup", name)
        g.Label = label
        if parent:
            self.groups[parent].addObject(g)
        self.groups[name] = g

    def add(self, grp, name, shape, color, transp=0):
        o = self.doc.addObject("Part::Feature", name)
        o.Shape = shape
        self.groups[grp].addObject(o)
        # cor gravada no próprio objeto: sobrevive à geração sem interface (cad/tools/cores.py aplica na GUI)
        o.addProperty("App::PropertyColor", "Cor", "Visual", "cor da peça")
        o.addProperty("App::PropertyInteger", "Transparencia", "Visual", "0..100")
        o.Cor, o.Transparencia = tuple(color[:3]), int(transp)
        if App.GuiUp:
            o.ViewObject.ShapeColor = color
            o.ViewObject.Transparency = transp
        return o


# subgrupos do conjunto Y (pasta G_Stage): (objeto, rótulo, anda com a mesa?, prefixos dos nomes).
# make grupo G=mesa/carro extrai um deles (o nome curto é o que vem depois de "G_Y_").
Y_SUBGRUPOS = [
    ("G_Y_mesa", "Mesa e placa", True, ("Table", "PCB_Board", "Tbl_", "Reg_")),
    ("G_Y_carro", "Carro (LM8LUU + blocos)", True, ("LM8LUU_", "Blk_")),
    ("G_Y_porca", "Porca do fuso (T8 + suporte)", True, ("Nut_T8", "NutBracket")),
    ("G_Y_guias", "Guias (varões Ø8)", False, ("Rod_8mm_",)),
    ("G_Y_acionamento", "Acionamento (fuso, 608, motor)", False,
     ("LeadScrew", "Bearing_608", "Collar_8", "NEMA17", "Motor_", "Coupler")),
    ("G_Y_fimcurso", "Fim de curso", False, ("Endstop",)),
]

# subgrupos da óptica (pasta G_Optics): (objeto, rótulo, prefixos dos nomes).
OPTICS_SUBGRUPOS = [
    ("G_O_base", "Base óptica", ("LSU_BaseOptica",)),
    ("G_O_ajuste", "Suporte ajustável do espelho do fundo", ("LSU_MirrorMount",)),
    ("G_O_lentes", "Garras e calços das lentes", ("LSU_LensClamp", "LSU_LensShim")),
    ("G_O_rotor", "Rotor e motor", ("LSU_Polygon", "LSU_MotorPCB", "LSU_FlatCable", "LSU_RotorMount")),
    ("G_O_espelhos", "Espelhos, lentes e janela",
     ("LSU_Lens", "LSU_BackMirror", "LSU_FinalMirror")),
    ("G_O_ld405", "Diodo 405 nm", ("LSU_LD405", "LSU_Laser405", "LSU_LaserMount")),
    ("G_O_feixes", "Feixes e varredura (visual)", ("Beam_", "Scan_Line")),
]


def lm8luu(L=45.0):
    b = Part.makeCylinder(7.5, L, V(0, -L / 2, 0), V(0, 1, 0))
    return b.cut(Part.makeCylinder(4.0, L, V(0, -L / 2, 0), V(0, 1, 0)))


def build():
    doc = get_doc()
    B = Builder(doc)
    g = derivadas(P)
    e, xb, xin, fx, travel, edf, edb, tp_min, tp_back, fy, tp_max, tc_mid, sy, tp, sz, motor_top, z_rod, end_h, z_tb, z_board, z_focus, z_exit, ew, seat, es_xc, es_zs, es_yb, es_pilot = (g[k] for k in ('e', 'xb', 'xin', 'fx', 'travel', 'edf', 'edb', 'tp_min', 'tp_back', 'fy', 'tp_max', 'tc_mid', 'sy', 'tp', 'sz', 'motor_top', 'z_rod', 'end_h', 'z_tb', 'z_board', 'z_focus', 'z_exit', 'ew', 'seat', 'es_xc', 'es_zs', 'es_yb', 'es_pilot'))

    fix = []                                          # (parafuso, porca T)

    # ================= Base: 2 longarinas + cabeceiras impressas =================
    B.group("G_Frame", "Base (2 longarinas + cabeceiras)")
    for name, sgn in (("Frame_Y_L", -1), ("Frame_Y_R", 1)):
        B.add("G_Frame", name, moved(profiles.extrusion_2020(fy, "Y"), sgn * xb - e / 2, 0, 0), COL["alu"])

    front, fx_front = cabeceira.cabeceira(P, g, True)
    back, fx_back = cabeceira.cabeceira(P, g, False)
    fix += fx_front + fx_back
    motor_holes = lambda: cabeceira.furos_motor(sz)  # noqa: E731
    B.group("G_Stage", "Mesa Y")
    if P["endstop"]:
        # micro chave na cabeceira de trás, acionada pelo bloco do LM8LUU da esquerda (parts/cabeceira.py)
        es_comp, es_cols = cabeceira.micro_chave(g)
        es_obj = B.add("G_Stage", "Endstop_Switch", es_comp, COL["black"])
        if App.GuiUp:
            es_obj.ViewObject.DiffuseColor = es_cols
    B.add("G_Frame", "End_Front_print", front, COL["print"])
    cap_back = B.add("G_Frame", "End_Back_print", back, COL["print"])
    if P["feet"]:
        pads = []
        for sgn in (-1, 1):
            for wy0 in (0.0, fy - ew):
                for yy in (wy0 + 7.0, wy0 + ew - 7.0):
                    pads.append(Part.makeCylinder(6.0, 2.0, V(sgn * (xb + P["foot_wall"] / 2), yy, -P["foot_h"] - 2.0)))
        B.add("G_Frame", "FootPads", Part.makeCompound(pads), COL["black"])
    else:
        for side, sx in (("L", -1), ("R", 1)):
            for end, yy in (("Front", 0.0), ("Back", fy - 20.0)):
                foot = pe_perfil.pe(folga=P["profile_foot_clearance"], altura=P["pad_h"])
                B.add("G_Frame", f"Foot_Profile_{side}_{end}_print", moved(foot, sx * xb, yy, 0), COL["print"])
                pad = pe_perfil.borracha(altura=P["pad_h"])
                B.add("G_Frame", f"FootRubber_{side}_{end}", moved(pad, sx * xb, yy, 0), COL["black"])
                cx, cy = sx * xb, yy + 10.0
                screw_seat = profiles.P2020["slot_depth"] - 10.0  # ponta do M3×10 encosta no fundo do rasgo
                screw = fasteners.din912(3.0, 10.0)
                screw.rotate(V(0, 0, 0), V(1, 0, 0), 180)
                screw.translate(V(cx, cy, screw_seat))
                washer = moved(fasteners.washer_din125(3.0), cx, cy, screw_seat)
                nut = fasteners.nut_din934(3.0)
                nut.rotate(V(0, 0, 0), V(0, 0, 1), 30)
                nut.translate(V(cx, cy, 6.1 - 2 * P["profile_foot_clearance"] - 2.5))
                B.add("G_Frame", f"FootFix_{side}_{end}_Scr_M3x10_DIN912", screw, COL["steel"])
                B.add("G_Frame", f"FootFix_{side}_{end}_Washer_M3_DIN125", washer, COL["zinc"])
                B.add("G_Frame", f"FootFix_{side}_{end}_Nut_M3_DIN934", nut, COL["zinc"])

    # ================= Mesa Y =================
    f_ = mesa.furos(P, g)
    blk_holes, br_t, br_y0, br_ext, br_holes = (f_[k] for k in ("blk_holes", "br_t", "br_y0", "br_ext", "br_holes"))
    for side, sx in (("L", -1), ("R", 1)):
        xr = sx * P["rod_x"]
        B.add("G_Stage", f"Rod_8mm_{side}", moved(linear_motion.smooth_rod(fy), xr, 0, z_rod), COL["steel"])
        B.add("G_Stage", f"LM8LUU_{side}", moved(lm8luu(P["brg_len"]), xr, tp, z_rod), COL["steel"])
        blk = linear_motion.lm8uu_pillow_print(P["blk_above"], length=P["blk_len"], width=P["blk_w"],
                                               flange_w=P["blk_flange_w"], holes=blk_holes, ext_back=P["blk_ext_back"],
                                               keel=P["blk_keel"], slit=P["blk_slit"], head_side=-sx,   # cabeças do lado do fuso
                                               insert=(P["insert_m3_r"], P["insert_m3_d"]))
        B.add("G_Stage", f"LM8LUU_Block_{side}_print", moved(blk, xr, tp, z_rod), COL["print"])
        c_scr, c_wsh, c_nut = linear_motion.lm8uu_clamp_hardware(keel=P["blk_keel"], slit=P["blk_slit"], head_side=-sx)
        B.add("G_Stage", f"Blk_{side}_Scr_M3x12_DIN912", moved(Part.makeCompound(c_scr), xr, tp, z_rod), COL["steel"])
        B.add("G_Stage", f"Blk_{side}_Washer_M3_DIN125", moved(Part.makeCompound(c_wsh), xr, tp, z_rod), COL["zinc"])
        B.add("G_Stage", f"Blk_{side}_Nut_M3_DIN934", moved(Part.makeCompound(c_nut), xr, tp, z_rod), COL["zinc"])
    for nm, shp, ck in mesa.mesa(P, g):
        B.add("G_Stage", nm, shp, COL[ck])

    # fuso: do 608 (frente) até a ponta do eixo do motor
    shaft_tip = fy - 24.0
    coupler_y0 = shaft_tip - P["coupler_l"] / 2
    sc_y0 = -1.0                                      # passa o 608 e o anel de fora (Ø16 × 9, 1 mm saliente)
    sc_core, sc_thr = linear_motion.t8_screw(shaft_tip - 0.5 - sc_y0, P["screw_pitch"],
                                             int(P["screw_starts"]), P["screw_threaded"])
    B.add("G_Stage", "LeadScrew_Tr8_core", moved(sc_core, 0, sc_y0, sz), COL["steel"])
    if sc_thr.Solids:
        B.add("G_Stage", "LeadScrew_Tr8_thread", moved(sc_thr, 0, sc_y0, sz), COL["steel"])
    brg = Part.makeCylinder(11.0, 7.0, V(0, edf - 7.0, sz), V(0, 1, 0)).cut(
        Part.makeCylinder(4.0, 7.0, V(0, edf - 7.0, sz), V(0, 1, 0)))
    B.add("G_Stage", "Bearing_608", brg, COL["zinc"])
    # anéis de trava Ø8 (Ø16 × 9): um de cada lado do 608, encostados na pista de dentro
    for nm, cy in (("Collar_8_Out", edf - 7.0 - 9.0), ("Collar_8_In", edf)):
        col = Part.makeCylinder(8.0, 9.0, V(0, cy, sz), V(0, 1, 0)).cut(
            Part.makeCylinder(4.0, 9.0, V(0, cy, sz), V(0, 1, 0)))
        B.add("G_Stage", nm, col, COL["steel"])
    B.add("G_Stage", "Nut_T8", moved(linear_motion.t8_flange_nut(), 0, br_y0 + 3.5, sz), COL["copper"])   # flange no rebaixo do suporte
    bracket = linear_motion.t8_nut_bracket_print(z_tb - sz, depth=br_t, holes=br_holes, top_ext=br_ext, boss_r=13.3,
                                                 insert=(P["insert_m3_r"], P["insert_m3_d"]))
    B.add("G_Stage", "NutBracket_print", moved(bracket, 0, br_y0, sz), COL["print"])
    m_body, m_shaft = motors.nema17(P["nema_l"])
    for shp, nm, col in ((m_body, "NEMA17_Y", COL["black"]), (m_shaft, "NEMA17_Y_Shaft", COL["alu"])):
        s = shp.copy()
        s.rotate(V(0, 0, 0), V(1, 0, 0), 90)       # +Z -> -Y
        s.translate(V(0, fy, sz))
        B.add("G_Stage", nm, s, col)
    # fixação do motor: M3 DIN 912 + arruela DIN 125 no rebaixo, por dentro da cabeceira (+Y)
    y_seat = fy - P["motor_flange"]
    wt = fasteners.DIN125[3.0]["t"]
    m_scr, m_wsh = [], []
    for x, z in motor_holes():
        w = fasteners.washer_din125(3.0)
        w.rotate(V(0, 0, 0), V(1, 0, 0), 90)       # +Z -> -Y: arruela de y_seat - t a y_seat
        w.translate(V(x, y_seat, z))
        m_wsh.append(w)
        s = fasteners.din912(3.0, P["motor_screw_l"])
        s.rotate(V(0, 0, 0), V(1, 0, 0), 90)       # haste para +Y (entra no motor)
        s.translate(V(x, y_seat - wt, z))
        m_scr.append(s)
    B.add("G_Stage", f"Motor_Scr_M3x{P['motor_screw_l']:g}_DIN912", Part.makeCompound(m_scr), COL["steel"])
    B.add("G_Stage", "Motor_Washer_M3_DIN125", Part.makeCompound(m_wsh), COL["zinc"])
    B.add("G_Stage", "Coupler_5x8", moved(linear_motion.coupler_5x8(P["coupler_l"], P["coupler_d"]),
                                           0, coupler_y0, sz), COL["alu"])

    # ================= LSU Brother + berço =================
    B.group("G_LSU", "LSU (óptica + berço)")
    B.group("G_Optics", "Óptica (Brother LU7176001)", "G_LSU")
    B.group("G_Portal", "Berço da LSU (chapa + pilares + berços)", "G_LSU")
    lparts, linfo = lsu_brother.brother_parts(P["scan_len"], g["lsu_d"])
    lcol = dict(lsu_body=(0.22, 0.22, 0.24), steel=COL["steel"], glass=(0.55, 0.80, 0.95),
                mirror=(0.85, 0.88, 0.92), pcb=COL["pcb"], black=COL["black"], alu=COL["alu"], beam=COL["beam"],
                print=COL["print"], print2=COL["print2"], brass=(0.80, 0.65, 0.30),
                white=(0.92, 0.92, 0.88), wire_red=(0.85, 0.10, 0.10), wire_black=(0.08, 0.08, 0.08))
    z_low = None
    for nm, shp, ck, tr in lparts:
        mshp = moved(shp, 0, g["sy_lsu"], z_exit)
        if nm == "LSU_Case_print":
            z_low = mshp.BoundBox.ZMin
            continue                                  # case impressa removida temporariamente da montagem
        if nm in ("LSU_Lid_print", "LSU_Lid_Screws") or nm.startswith("LSU_FlatCable_"):
            continue
        B.add("G_Optics", nm, mshp, lcol[ck], transp=tr)
    half = P["scan_len"] / 2
    hw, zf = linfo["hw_final"], z_exit + linfo["final_mirror"].z
    fan = poly_face([(-hw, sy - 0.3, zf), (hw, sy - 0.3, zf), (half, sy - 0.3, z_focus), (-half, sy - 0.3, z_focus)])
    B.add("G_Optics", "Beam_Fan", fan.extrude(V(0, 0.6, 0)), COL["beam"], transp=60)
    B.add("G_Optics", "Scan_Line", Part.makeBox(P["scan_len"], 0.6, 0.2, V(-half, sy - 0.3, z_focus)), COL["beam"])
    for nm, shp, ck in base_optica.parts() + espelho_fundo.parts() + apoios_opticos.parts() + rotor_laser.parts():
        B.add("G_Optics", nm, moved(shp, 0, g["sy_lsu"], z_exit), lcol[ck])

    ct = P["cradle_t"]
    z_ct = z_low - P["cradle_clear"]                  # topo da chapa
    z_cb = z_ct - ct                                  # fundo da chapa = topo dos pilares
    # colunas antigas das orelhas (LSU_Standoffs_*) removidas temporariamente; mantemos as cotas
    # de referência (brackets) para preservar as dimensões da chapa e dos pilares até recriar os suportes
    brackets, base_holes = [], []
    for side, sgn in (("L", -1), ("R", 1)):
        cols = lsu_brother.standoffs(sgn, z_ct - z_exit, P["lsu_shim"])
        comp = Part.makeCompound([moved(c, 0, g["sy_lsu"], z_exit) for c, _ in cols])
        brackets.append(comp)
    # calços de foco (LSU_Shims) removidos junto com a carcaça da LSU
    tl, tw_, tt = linfo["tab_size"]

    # pilares na lateral de fora das longarinas (a mesa larga passa entre eles):
    # frente e trás, presos por 2 M5 no rasgo de fora; insertos M5 no topo
    yb_all = [b.BoundBox for b in brackets]
    cy0 = min(b.YMin for b in yb_all) - 4.0
    cy1 = max(b.YMax for b in yb_all) + 4.0
    posts, fx_posts, pinfo = berco.pilares(P, g, cy0, cy1, z_cb)
    fix += fx_posts
    for nm, shp, ck in posts:
        B.add("G_Portal", nm, shp, COL[ck])
    post_ys, post_x, xo, h_p, pl = (pinfo[k] for k in ("post_ys", "post_x", "xo", "h_p", "pl"))
    ccw, ccl = P["cap_col_w"], P["cap_col_l"]
    cy_c0 = fy - ew                                   # começa na frente da aba da cabeceira
    col_x = xo + ccw / 2
    col_y = cy_c0 + ccl / 2
    if ccw > 0:
        colz = Part.makeBox(ccw, ccl, h_p + P["foot_h"], V(xo, cy_c0, -P["foot_h"]))
        cap_shape = cap_back.Shape
        for sgn in (-1, 1):
            cb = colz.copy()
            cb.translate(V(0 if sgn > 0 else -2 * xo - ccw, 0, 0))
            cb = cb.cut(Part.makeCylinder(3.2, 10.0, V(sgn * col_x, col_y, z_cb - 10.0)))   # inserto M5
            cap_shape = cap_shape.fuse(cb)
        cap_back.Shape = cap_shape.removeSplitter()
    cmw = P["cap_mid_w"]
    if cmw > 0:                                       # coluna central: continua o topo da cabeceira de trás
        cy1 = max(cy1, fy)                            # a chapa chega até a coluna
        colm = Part.makeBox(cmw, edb, z_cb - end_h, V(-cmw / 2, fy - edb, end_h))
        colm = colm.cut(Part.makeCylinder(3.2, 10.0, V(0, fy - edb / 2, z_cb - 10.0)))     # inserto M5
        cap_back.Shape = cap_back.Shape.fuse(colm).removeSplitter()
    cw = max(b.XMax for b in yb_all) + 4.0
    plate = berco.chapa(P, g, z_cb, cy0, cy1, cw, post_ys, post_x, base_holes, col_x, col_y)
    if P["beam_mon"]:
        # monitor de potência fixo: bloco por baixo da chapa, sensor na sobra da varredura
        bm = dict(h=z_cb - (z_tb + P["table_t"] + P["beam_mon_clear"]))
        for x, y in beam_monitor.BM["screws"]:
            plate = plate.cut(Part.makeCylinder(1.25, ct, V(x, sy + y, z_cb)))      # rosca M3 na chapa
        bmcol = dict(black=COL["black"], steel=COL["steel"], pcb=(0.15, 0.15, 0.35),
                     white=(0.92, 0.92, 0.88), green=(0.10, 0.45, 0.20))
        for nm, shp, ck in beam_monitor.parts(bm):
            B.add("G_Portal", nm, moved(shp, 0, sy, z_cb), bmcol[ck])
        # raios que chegam ao sensor (espelho final -> face), para conferência visual
        bmd = dict(beam_monitor.BM, **bm)
        z_face = z_cb + beam_monitor.face_z(bmd)
        kf = lambda z: 1.0 - (1.0 - hw / half) * (z - z_focus) / (zf - z_focus)   # noqa: E731
        a2 = bmd["active"] / 2
        xf0, xf1 = (bmd["x_c"] - a2) / kf(z_face), (bmd["x_c"] + a2) / kf(z_face)
        ray = poly_face([(xf0 * hw / half, sy - 0.3, zf), (xf1 * hw / half, sy - 0.3, zf),
                         (bmd["x_c"] + a2, sy - 0.3, z_face), (bmd["x_c"] - a2, sy - 0.3, z_face)])
        B.add("G_Optics", "Beam_Monitor", ray.extrude(V(0, 0.6, 0)), COL["beam"], transp=40)
    if P["focus_ptr"]:
        # medidor de foco sob a LSU, onde o fundo da carcaça sobe: o bloco fica numa janela da chapa
        # (a parte da frente dele, com os módulos), preso por uma lingueta sob a chapa, atrás da
        # janela; os pontos se juntam no topo da placa
        fp = dict(ht=z_cb - z_focus)
        cy_fp = P["focus_ptr_y"] - focus_pointer.FP["y_t"]                 # y local 0 = borda de trás da janela
        wx0, wx1, wy0, wy1 = focus_pointer.window()                       # a parte de cima do bloco passa por ela
        plate = plate.cut(Part.makeBox(wx1 - wx0, wy1 - wy0, ct, V(wx0, cy_fp + wy0, z_cb)))
        for x, y in focus_pointer.FP["screws"]:
            plate = plate.cut(Part.makeCylinder(1.25, ct, V(x, cy_fp + y, z_cb)))    # rosca M3 na chapa
        fpcol = dict(print=COL["print"], print2=COL["print2"], brass=(0.80, 0.65, 0.30), glass=(0.55, 0.80, 0.95),
                     black=COL["black"], steel=COL["steel"], red=(0.95, 0.10, 0.10), wire=(0.70, 0.12, 0.10))
        for nm, shp, ck in focus_pointer.parts(fp):
            B.add("G_Portal" if not nm.startswith("Beam_") else "G_Optics", nm, moved(shp, 0, cy_fp, z_cb),
                  fpcol[ck], transp=30 if ck == "red" else 0)
    B.add("G_Portal", "LSU_Cradle", plate, COL["alu"])

    # ================= Fixações =================
    B.group("G_Fix", "Fixações")
    B.add("G_Fix", f"Fix_M5x12_DIN912_x{len(fix)}", Part.makeCompound([f[0] for f in fix]), COL["black"])
    B.add("G_Fix", f"Fix_TNut_M5_x{len(fix)}", Part.makeCompound([f[1] for f in fix]), COL["steel"])
    B.add("G_Fix", f"Fix_Washer_M5_x{len(fix)}", Part.makeCompound([f[2] for f in fix]), COL["zinc"])

    # ================= Mesa móvel (arrastável em Y) =================
    # subgrupos do conjunto Y: o que anda com a mesa fica dentro da Mesa_Movel (App::Part)
    st = B.groups["G_Stage"]
    mov = doc.addObject("App::Part", "Mesa_Movel")
    mov.Label = "Mesa móvel (arraste em Y)"
    st.addObject(mov)
    for gname, label, movel, pref in Y_SUBGRUPOS:
        sg = doc.addObject("App::DocumentObjectGroup", gname)
        sg.Label = label
        (mov if movel else st).addObject(sg)
        for o in list(st.Group):
            if o.TypeId == "Part::Feature" and o.Name.startswith(pref):
                st.removeObject(o)
                sg.addObject(o)
    sobra = [o.Name for o in st.Group if o.TypeId == "Part::Feature"]
    if sobra:
        print(f"  aviso: peças do conjunto Y sem subgrupo (Y_SUBGRUPOS): {sobra}")
    for prop, val in (("CursoMin", tp_min - tp), ("CursoMax", tp_max - tp)):
        mov.addProperty("App::PropertyFloat", prop, "Curso", "deslocamento Y válido (mm)")
        setattr(mov, prop, val)

    # subgrupos da óptica (pasta G_Optics)
    opt_grp = B.groups["G_Optics"]
    for gname, label, pref in OPTICS_SUBGRUPOS:
        sg = doc.addObject("App::DocumentObjectGroup", gname)
        sg.Label = label
        opt_grp.addObject(sg)
        for o in list(opt_grp.Group):
            if o.TypeId == "Part::Feature" and o.Name.startswith(pref):
                opt_grp.removeObject(o)
                sg.addObject(o)
    sobra_o = [o.Name for o in opt_grp.Group if o.TypeId == "Part::Feature"]
    if sobra_o:
        print(f"  aviso: peças da óptica sem subgrupo (OPTICS_SUBGRUPOS): {sobra_o}")

    # ================= BOM: o que não está modelado =================
    bom.write_extras(doc, [
        ("Inserto roscado M3 x 5,7 (heat-set, furo Ø4,0)", "Fixação", "", 8 + 4, "topo dos blocos LM8LUU (8) e do suporte da porca T8 (4)"),
        ("Parafuso M3x12 DIN 912", "Fixação", "", 4, "porca T8 -> suporte (rosqueia no plástico, furo Ø2,8)"),
        ("Inserto roscado M3 x 4 (heat-set, furo Ø4,0)", "Fixação", "", 4, "trava dos varões: topo das cabeceiras"),
        ("Parafuso sem cabeça M3x6 DIN 916 (ponta copo)", "Fixação", "", 4, "trava dos varões: aperta o varão pelo inserto"),
        ("Parafuso M3x10 DIN 912", "Fixação", "", 2, "esquadro de registro -> mesa (macho M3)"),
        ("Arruela M3 DIN 125", "Fixação", "", 2, "esquadro de registro: sob a cabeça"),
        ("Parafuso M5x10 DIN 912", "Fixação", "", 4 * len(post_ys) + (2 if ccw > 0 else 0), "chapa do berço -> pilares e colunas da cabeceira"),
        ("Inserto roscado M5 (heat-set)", "Fixação", "", 4 * len(post_ys) + (2 if ccw > 0 else 0), "topo dos pilares e das colunas da cabeceira"),
        ("Parafuso M3x10 DIN 912", "Fixação", "", 6, "colunas da LSU -> chapa (por baixo)"),
        ("Parafuso M3x10 DIN 912", "Fixação", "", 6, "orelhas da LSU -> colunas (no lugar dos Taptite M3x6)"),
        ("Inserto roscado M3 (heat-set)", "Fixação", "", 12, "colunas da LSU (6 no topo, 6 na base)"),
        ("Arruela M3 (calço de foco, sortidas)", "Fixação", "", 18, "ajuste de foco: calços sob as orelhas"),
        ("Parafuso M3x8 DIN 912", "Fixação", "", 6, "tampa plana da caixa da LSU -> bossas do rim (insertos M3)"),
        ("Inserto roscado M3 x 5,7 (heat-set, furo Ø4,0)", "Fixação", "", 6, "bossas do rim da caixa da LSU (tampa)"),
        ("Parafuso M2x10 autoatarraxante cabeça panela", "Fixação", "", 2, "micro chave -> cabeceira de trás (de cima)"),
        ("Pasta térmica (não condutiva)", "Outros", "", 1, "diodo 405: módulo -> sela"),
        ("Fio de silicone 26 AWG, vermelho e preto", "Outros", "", 1, "diodo 405: ~15 cm de cada (pinos -> J1)"),
        ("Cabo 4 vias blindado ~0,2 mm² (alimentação, GND, EN, MOD)", "Outros", "", 1,
         "diodo 405: driver -> eletrônica principal, malha no GND do driver; comprimento conforme montagem"),
        ("Terminais crimpáveis JST-PH e JST-XH", "Outros", "", 1, "kit; 2 PH + 4 XH"),
    ] + ([
        ("Cabo blindado 3 vias ~0,2 mm², ~0,6 m", "Outros", "", 1,
         "monitor de potência: placa do TIA -> Pico (3V3, GND, saída -> ADC)"),
        ("Resistores e capacitores 0805/PTH sortidos (TIA)", "Outros", "", 1,
         "monitor de potência: Rf 10–47 kΩ, Cf 10–100 pF, filtro RC, desacoplamento 100 nF"),
    ] if P["beam_mon"] else []) + ([
        ("Cabo 2 vias ~0,2 mm², ~0,6 m", "Outros", "", 1, "medidor de foco: módulos -> 5 V (chave ou pino do Pico)"),
        ("Cola epóxi bicomponente", "Outros", "", 1, "medidor de foco: fixa os módulos 650 nm no bloco e no balancim"),
    ] if P["focus_ptr"] else []))

    # ================= Parâmetros =================
    sh = doc.addObject("Spreadsheet::Sheet", "Params")
    derived = dict(frame_x=fx, frame_y=fy, scan_y=sy, z_rod=z_rod, z_table=z_tb, z_focus=z_focus,
                   z_lsu_exit=z_exit, lsu_focus_real=g["opt"]["focus"], scan_y_lsu=g["sy_lsu"], z_lsu_low=z_low, z_cradle_top=z_ct, post_h=h_p,
                   travel_min=tp_min, travel_max=tp_max)
    sh.set("A1", "Parâmetro"); sh.set("B1", "Valor (mm)")
    for row, (k, v) in enumerate(list(P.items()) + [("--derivados--", "")] + list(derived.items()), start=2):
        sh.set(f"A{row}", str(k))
        sh.set(f"B{row}", "" if v == "" else ("'" + v if isinstance(v, str) else str(round(float(v), 2))))

    doc.recompute()
    if _OUT:
        os.makedirs(_OUT, exist_ok=True)
    bom.update(doc, **BOM_PATHS)
    doc.saveAs(DOC_PATH)
    if App.GuiUp:
        import FreeCADGui as Gui
        Gui.SendMsgToActiveView("ViewFit")
    print("v2 MVP  base %.0fx%.0f  scan_y=%.1f  z_rod=%.0f  z_mesa=%.0f  z_foco=%.1f  z_boca=%.1f  z_lsu_min=%.1f"
          "  chapa=%.1f..%.1f  pilar=%.1f  chapa %.0fx%.0f  curso=%.1f..%.1f"
          % (fx, fy, sy, z_rod, z_tb, z_focus, z_exit, z_low, z_cb, z_ct, h_p, 2 * cw, cy1 - cy0, tp_min, tp_max))
    return doc


build()
