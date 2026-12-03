"""Gerador da v2 (MVP) do PCB Laser: simples, barata e compacta.

Uso dentro do FreeCAD (console Python ou via MCP):
    exec(open("/home/gustavo/apps/pcb-laser/cad/gen_mvp.py").read())

Documento: cad/mvp.FCStd (a v1 fica em cad/versions/v1/).
Depois de gerar, confira com cad/checks.py (ou cad/checar.sh --gerar, sem interface).

Conceito:
    - Só 2 perfis 2020 (longarinas). Nada de travessas: duas CABECEIRAS impressas
      amarram as longarinas e seguram os varões; a da frente leva o 608 do fuso e o
      fim de curso; a de trás leva o motor (acoplador dentro dela).
    - Mesa em varões Ø8 + 1 LM8LUU (longo) por lado.
    - Fuso Tr8 + NEMA17 atrás.
    - LSU: Brother LU7176001 (MFC-8890DW), foco a ~18 mm da janela -> fica BAIXA.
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

_CAD_DIR = "/home/gustavo/apps/pcb-laser/cad"
if _CAD_DIR not in sys.path:
    sys.path.insert(0, _CAD_DIR)
for _k in [k for k in sys.modules if k in ("parts", "bom") or k.startswith("parts.")]:
    del sys.modules[_k]
import bom  # noqa: E402
from parts import beam_monitor, fasteners, linear_motion, lsu_brother, motors, profiles  # noqa: E402
from parts._util import moved, poly_face, round_edges, rounded_box  # noqa: E402

P = dict(
    # --- placa / mesa ---
    board_x=150.0, board_y=150.0, board_t=1.6,
    table_x=165.0, table_y=160.0, table_t=3.0,     # mesa em alumínio 3 mm (esquadro à esquerda)
    travel_margin=10.0, end_clear=2.0,
    # --- base ---
    ext=20.0,
    xb=80.0,                  # ±X do centro das longarinas (largura externa = 2·xb + 20)
    rod_x=50.0,
    brg_len=45.0,             # LM8LUU
    blk_len=49.0, blk_w=26.0,
    blk_above=12.0,           # eixo do varão -> fundo da mesa
    end_d_front=15.0,         # cabeceira da frente: profundidade (608 de 7 mm + micro chave; FEM: >= 14)
    end_d_back=16.0,          # cabeceira de trás: profundidade (FEM: >= 14; o acoplador avança para dentro)
    back_extra=4.0,           # perfil +4 mm atrás: folga acoplador -> suporte da porca no fim do curso
    motor_flange=11.0,        # plástico entre o fundo do rebaixo dos M3 e a face do motor
    motor_grow_bot=3.5,       # bloco do motor cresce embaixo (parede do rebaixo dos M3: 6 mm)
    motor_grow_top=1.0,       # e em cima (3,5 mm; a mesa passa 1 mm acima no fim do curso)
    motor_cb_d=8.0,           # rebaixo dos M3 do motor: Ø para a arruela DIN 125 (Ø7) + folga de impressão
    motor_screw_l=16.0,       # M3 DIN 912: 0,5 de arruela + 11 de plástico + 4,5 na rosca do motor
    end_wing=32.5,            # cabeceira: aba sobre a longarina (Y) = 3 paredes + 2 rebaixos Ø11
    wing_cb_wall=3.5,         # parede mínima em volta dos rebaixos dos M5 das abas (pontas e entre eles)
    end_style="skeleton",     # "skeleton" (vigas + janelas) ou "solid" (bloco maciço)
    end_beam=12.0,            # esqueleto: altura da viga de baixo (Z)
    end_top=10.0,             # esqueleto: altura da banda de cima (Z)
    end_beam_back=8.0,        # trás (menos carregada, FEM): viga de baixo
    end_top_back=8.0,         # trás: banda de cima
    wing_gusset=9.8,          # esqueleto: raio do canto aba/ombro (onde a FEM dava o pico); + R2 do topo ≈ degrau de 12
    shoulder_in=7.0,          # o degrau aba/ombro recua isto para dentro (o raio não invade o rebaixo do M5)
    end_r_out=2.0,            # cabeceiras: raio das quinas de fora
    end_r_in=3.0,             # cabeceiras: raio dos cantos de dentro e das janelas
    foot_r=5.0,               # cabeceiras: raio do canto pé/viga de baixo
    end_r_root=5.0,           # cabeceiras: raio vertical onde a aba sai do corpo
    hub_r=16.0,               # esqueleto: raio do cubo do 608 (frente)
    motor_hw=24.0,            # esqueleto: meia largura do bloco do motor (trás)
    wing_h=12.0,              # altura da aba sobre a longarina (M5x12, cabeça em rebaixo)
    # --- fuso / motor ---
    screw_z=22.0,             # eixo do fuso (608 na cabeceira da frente)
    screw_pitch=2.0, screw_starts=1, screw_threaded=True,
    nema_l=40.0, coupler_l=25.0, coupler_d=19.0,
    # --- óptica: Brother LU7176001 (ver parts/lsu_brother.py) ---
    scan_len=150.0,           # largura útil da linha (centro dos ~216 mm da LSU)
    lsu_focus=18.2,           # boca da janela -> plano focal (medido no manual, ±15%)
    lsu_shim=2.0,             # calço nominal sob cada orelha (foco: tira/põe arruelas)
    # --- berço da LSU ---
    cradle_t=3.0,             # chapa de alumínio
    cradle_clear=2.0,         # ponto mais baixo da LSU -> topo da chapa
    post_l=32.0, post_w=20.0, post_wall=5.0,   # pilares impressos na lateral de fora das longarinas
    # --- extras ---
    feet=True, foot_h=10.0,   # pés integrados às cabeceiras: altura abaixo das longarinas
    foot_wall=0.0,            # parede do lado de fora da longarina (0 = sem: perfil aparente por fora)
    foot_block=10.0,          # pé: bloco sob o ombro (X), junto da longarina; o miolo fica foot_h acima do chão
    endstop=True,
    registration=True,
    beam_mon=True,            # monitor de potência fixo (BPW34 sob o berço, na ponta da varredura)
    beam_mon_clear=3.0,       # fundo do bloco do monitor -> topo da mesa
)

DOC_NAME = "mvp"
DOC_PATH = os.path.join(_CAD_DIR, "mvp.FCStd")
BOM_PATHS = dict(csv_path=os.path.join(_CAD_DIR, "bom_v2.csv"),
                 totals_path=os.path.join(_CAD_DIR, "bom_v2_totais.csv"),
                 md_path=os.path.join(os.path.dirname(_CAD_DIR), "docs", "bom_v2.md"),
                 title="v2 MVP", source="cad/mvp.FCStd")

COL = dict(
    alu=(0.75, 0.77, 0.80), steel=(0.35, 0.37, 0.40), black=(0.12, 0.12, 0.12),
    pcb=(0.10, 0.45, 0.20), copper=(0.80, 0.50, 0.25), beam=(0.55, 0.20, 0.95),
    print=(0.95, 0.55, 0.10), print2=(0.20, 0.55, 0.85), table=(0.55, 0.58, 0.62),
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

    def group(self, name, label):
        g = self.doc.addObject("App::DocumentObjectGroup", name)
        g.Label = label
        self.groups[name] = g

    def add(self, grp, name, shape, color, transp=0):
        o = self.doc.addObject("Part::Feature", name)
        o.Shape = shape
        self.groups[grp].addObject(o)
        if App.GuiUp:
            o.ViewObject.ShapeColor = color
            o.ViewObject.Transparency = transp
        return o


def lm8luu(L=45.0):
    b = Part.makeCylinder(7.5, L, V(0, -L / 2, 0), V(0, 1, 0))
    return b.cut(Part.makeCylinder(4.0, L, V(0, -L / 2, 0), V(0, 1, 0)))


def top_screw(x, y, z_face, seat, length=12.0):
    """M5 DIN 912 + arruela, vertical, numa porca T no rasgo de cima da longarina (rasgo ao longo de Y)."""
    return fasteners.slot_screw_washer(V(x, y, z_face), V(0, 0, 1), V(0, 1, 0), length, seat)


def build():
    doc = get_doc()
    B = Builder(doc)
    e, xb = P["ext"], P["xb"]
    xin = xb - e / 2                                 # face interna das longarinas
    fx = 2 * xb + e
    travel = P["board_y"] + P["travel_margin"]
    edf, edb = P["end_d_front"], P["end_d_back"]
    tp_min = edf + P["end_clear"] + P["blk_len"] / 2
    tp_back = edb + P["end_clear"] + P["blk_len"] / 2 + P["back_extra"]   # traseira -> carro no fim
    fy = float(math.ceil(tp_min + travel + tp_back))
    tp_max = fy - tp_back
    tc_mid = (tp_min + tp_max) / 2
    sy = tc_mid                                       # linha de varredura no meio do curso
    tp = tc_mid                                       # posição desenhada do carro

    # alturas: a mesa passa por cima do motor e das cabeceiras
    sz = P["screw_z"]
    motor_top = sz + 42.3 / 2
    z_rod = math.ceil(motor_top + 2.0 - P["blk_above"])
    end_h = z_rod + 10.0
    z_tb = z_rod + P["blk_above"]                     # fundo da mesa
    z_board = z_tb + P["table_t"]
    z_focus = z_board + P["board_t"]
    z_exit = z_focus + P["lsu_focus"]                 # boca da janela da LSU

    fix = []                                          # (parafuso, porca T)

    # ================= Base: 2 longarinas + cabeceiras impressas =================
    B.group("G_Frame", "Base (2 longarinas + cabeceiras)")
    for name, sgn in (("Frame_Y_L", -1), ("Frame_Y_R", 1)):
        B.add("G_Frame", name, moved(profiles.extrusion_2020(fy, "Y"), sgn * xb - e / 2, 0, 0), COL["alu"])

    ew = P["end_wing"]
    seat = 6.0                                        # plástico sob a arruela do M5 (rebaixo Ø11)

    def motor_holes():
        return [(sx * 15.5, sz + szz * 15.5) for sx in (-1, 1) for szz in (-1, 1)]

    def end_piece(front):
        ed = edf if front else edb
        y0 = 0.0 if front else fy - ed
        wy0 = 0.0 if front else fy - ew
        def prism(x0, x1, z0, z1):                    # perfil XZ extrudado na profundidade
            return Part.makeBox(x1 - x0, ed, z1 - z0, V(x0, y0, z0))

        wing_h = P["wing_h"] if P["end_style"] == "skeleton" else end_h - e
        bits = [Part.makeBox(e, ew, wing_h, V(sgn * xb - e / 2, wy0, e)) for sgn in (-1, 1)]
        if P["end_style"] == "solid":
            bits.append(prism(-xin, xin, 0, end_h))
        else:
            # Esqueleto: a carga que manda (empuxo do fuso / esquadro) flete a peça em Y;
            # a rigidez vem da altura total de material em cada X, então ficam uma viga
            # embaixo, uma banda em cima, os ombros (varão + encosto na longarina) e o cubo.
            hb, ht = (P["end_beam"], P["end_top"]) if front else (P["end_beam_back"], P["end_top_back"])
            xs = P["rod_x"] - 9.0                       # começo do ombro (parede de 5 mm no varão)
            bits += [prism(-xin, xin, 0, hb), prism(-xin, xin, end_h - ht, end_h)]
            for sgn in (-1, 1):
                bits.append(prism(min(sgn * xs, sgn * xin), max(sgn * xs, sgn * xin), 0, end_h))
            if front:
                r = P["hub_r"]
                bits += [Part.makeCylinder(r, ed, V(0, y0, sz), V(0, 1, 0)), prism(-r, r, 0, end_h)]
                if P["endstop"]:                       # blocos da micro chave (simétricos)
                    bits += [prism(-46.0, -P["hub_r"] + 2, z_rod - 8.0, end_h), prism(P["hub_r"] - 2, 46.0, z_rod - 8.0, end_h)]
            else:
                mh = P["motor_hw"]
                gb, gt = P["motor_grow_bot"], P["motor_grow_top"]               # parede em volta dos rebaixos dos M3
                bits.append(prism(-mh, mh, -gb, end_h + gt))
        if P["feet"]:
            # pé integrado: a cabeceira pega a ponta da longarina por cima (aba), por baixo
            # (apoio) e por dentro (corpo) e desce foot_h. Só os cantos descem: o miolo fica
            # foot_h acima do chão (economiza filamento e a máquina não manca)
            fh, fw_ = P["foot_h"], P["foot_wall"]
            for sgn in (-1, 1):
                fb = P["foot_block"]
                bits.append(prism(min(sgn * (xin - fb), sgn * xin), max(sgn * (xin - fb), sgn * xin), -fh, 0.0))
                x0 = xb - e / 2 if sgn > 0 else -xb - e / 2 - fw_
                bits.append(Part.makeBox(e + fw_, ew, fh, V(x0, wy0, -fh)))              # apoio
                if fw_ > 0:                                                              # parede de fora
                    xw = xb + e / 2 if sgn > 0 else -xb - e / 2 - fw_
                    bits.append(Part.makeBox(fw_, ew, fh + e + wing_h, V(xw, wy0, -fh)))
        body = bits[0].fuse(bits[1:]).removeSplitter()
        si = P["shoulder_in"]
        if si > 0:                                      # degrau aba/ombro mais perto dos varões
            for sgn in (-1, 1):
                x0 = xin - si if sgn > 0 else -xin
                body = body.cut(Part.makeBox(si, fy + 2.0, end_h, V(x0, -1.0, e + P["wing_h"])))
            body = body.removeSplitter()
        ri = P["end_r_in"]
        if P["end_style"] == "skeleton":                # janela no ombro, abaixo do varão
            for sgn in (-1, 1):
                wx0, wx1 = P["rod_x"] - 4.0, xin - 7.0
                wz0, wz1 = P["end_beam"] if front else P["end_beam_back"], z_rod - 9.0 - 3.0
                if wx1 - wx0 > 6 and wz1 - wz0 > 6:
                    body = body.cut(rounded_box(min(sgn * wx0, sgn * wx1), max(sgn * wx0, sgn * wx1),
                                                y0 - 1, y0 + ed + 1, wz0, wz1, ri))

        # canto vertical onde a aba e o pé passam do corpo (aba mais funda que o corpo)
        y_in = y0 + ed if front else y0
        def radius_z(m, concave):
            if not concave or abs(m.y - y_in) > 0.01:
                return 0.0
            ok = abs(abs(m.x) - xin) < 0.01
            return P["end_r_root"] if ok and m.z < 0 else 0.0     # só nos pés (na aba ele embolava no R9,8)
        if ew > ed and P["end_r_root"] > 0:
            body, bad = round_edges(body, V(0, 0, 1), radius_z)
            for r, pt in bad:
                print(f"  aviso: cabeceira {'frente' if front else 'trás'}: raiz da aba R{r} em "
                      f"x={pt.x:.1f} z={pt.z:.1f} ficou viva")

        # arredonda o perfil (arestas paralelas a Y). O encaixe da longarina fica vivo.
        def radius(m, concave):
            ax = abs(m.x)
            if xin - 0.01 <= ax <= xin + e + 0.01 and -0.01 <= m.z <= e + 0.01:
                return 0.0                              # canto onde a longarina encosta
            if concave and abs(ax - (xin - P["shoulder_in"])) < 0.01 and abs(m.z - (e + P["wing_h"])) < 0.01:
                return P["wing_gusset"]                 # canto aba/ombro
            if concave and P["feet"] and abs(ax - (xin - P["foot_block"])) < 0.01 and abs(m.z) < 0.01:
                return P["foot_r"]                      # canto pé/viga
            if P["feet"] and m.z < -P["foot_h"] + 0.01:
                return 0.0                              # sola do pé: fica reta (pastilhas)
            if not front and abs(ax - P["motor_hw"]) < 0.01 and max(P["motor_grow_bot"], P["motor_grow_top"]) > 0:
                g = P["motor_grow_bot"] if m.z < e else P["motor_grow_top"]
                return min(1.5, 0.45 * g)               # degrau do bloco do motor
            return ri if concave else P["end_r_out"]
        body, bad = round_edges(body, V(0, 1, 0), radius)
        for r, pt in bad:
            print(f"  aviso: cabeceira {'frente' if front else 'trás'}: canto R{r} em "
                  f"x={pt.x:.1f} z={pt.z:.1f} ficou vivo")
        for sgn in (-1, 1):                          # varões (furo passante)
            body = body.cut(Part.makeCylinder(4.0, ed, V(sgn * P["rod_x"], y0, z_rod), V(0, 1, 0)))
            wc = P["wing_cb_wall"] + 5.5             # centro do M5: parede + raio do rebaixo Ø11
            for yy in (wy0 + wc, wy0 + ew - wc):      # M5 nas abas -> rasgo de cima
                body = body.cut(Part.makeCylinder(2.75, end_h - e, V(sgn * xb, yy, e)))
                body = body.cut(Part.makeCylinder(5.5, end_h, V(sgn * xb, yy, e + seat)))   # arruela Ø10
                fix.append(top_screw(sgn * xb, yy, e, seat))
        if front:
            # 608 no lado de dentro + furo do fuso
            body = body.cut(Part.makeCylinder(5.5, ed, V(0, y0, sz), V(0, 1, 0)))
            body = body.cut(Part.makeCylinder(11.1, 7.0, V(0, ed - 7.0, sz), V(0, 1, 0)))
        else:
            # acoplador dentro da cabeceira; motor na face de trás (4 M3, 31 mm)
            body = body.cut(Part.makeCylinder(12.0, ed, V(0, y0, sz), V(0, 1, 0)))
            # M3 + arruela por dentro: rebaixo de 7 mm (cabeça embutida), motor_flange de plástico sob a arruela
            mf = P["motor_flange"]
            for x, z in motor_holes():
                c = V(x, y0, z)
                body = body.cut(Part.makeCylinder(1.7, ed, c, V(0, 1, 0)))
                body = body.cut(Part.makeCylinder(P["motor_cb_d"] / 2, ed - mf, c, V(0, 1, 0)))
        return body

    front = end_piece(True)
    if P["endstop"]:
        # micro chave no rebaixo da face de dentro, acionada pelo bloco do LM8LUU da esquerda
        # rebaixo nos dois lados: a chave pode ir na esquerda (modelada) ou na direita
        sw = Part.makeBox(20.0, 6.5, 10.0, V(-42.0, edf - 6.5, z_rod - 4.0))
        front = front.cut(sw).cut(Part.makeBox(20.0, 6.5, 10.0, V(22.0, edf - 6.5, z_rod - 4.0)))
        lever = Part.makeBox(16.0, 1.5, 2.0, V(-41.0, edf, z_rod))
        B.group("G_Stage", "Mesa Y")
        B.add("G_Stage", "Endstop_Switch", sw.fuse(lever), COL["black"])
    else:
        B.group("G_Stage", "Mesa Y")
    B.add("G_Frame", "End_Front_print", front, COL["print"])
    B.add("G_Frame", "End_Back_print", end_piece(False), COL["print"])
    if P["feet"]:                                     # pastilhas de borracha sob os 4 cantos
        pads = []
        for sgn in (-1, 1):
            for wy0 in (0.0, fy - ew):
                for yy in (wy0 + 7.0, wy0 + ew - 7.0):
                    pads.append(Part.makeCylinder(6.0, 2.0, V(sgn * (xb + P["foot_wall"] / 2), yy, -P["foot_h"] - 2.0)))
        B.add("G_Frame", "FootPads", Part.makeCompound(pads), COL["black"])

    # ================= Mesa Y =================
    for side, sx in (("L", -1), ("R", 1)):
        xr = sx * P["rod_x"]
        B.add("G_Stage", f"Rod_8mm_{side}", moved(linear_motion.smooth_rod(fy), xr, 0, z_rod), COL["steel"])
        B.add("G_Stage", f"LM8LUU_{side}", moved(lm8luu(P["brg_len"]), xr, tp, z_rod), COL["steel"])
        blk = linear_motion.lm8uu_block_print(10.0, P["blk_above"], length=P["blk_len"], width=P["blk_w"],
                                              holes_y=(-15.0, 15.0))
        B.add("G_Stage", f"LM8LUU_Block_{side}_print", moved(blk, xr, tp, z_rod), COL["print"])
    table = Part.makeBox(P["table_x"], P["table_y"], P["table_t"], V(-P["table_x"] / 2, tp - P["table_y"] / 2, z_tb))
    for sx in (-1, 1):
        for dy in (-15.0, 15.0):
            for bx in (-9.5, 9.5):
                table = table.cut(Part.makeCylinder(1.7, P["table_t"], V(sx * P["rod_x"] + bx, tp + dy, z_tb)))
    bx2, by2 = P["board_x"] / 2, P["board_y"] / 2
    board = Part.makeBox(P["board_x"], P["board_y"], P["board_t"], V(-bx2, tp - by2, z_board))
    B.add("G_Stage", "Table", table, COL["table"])
    B.add("G_Stage", "PCB_Board", board, COL["pcb"])
    if P["registration"]:
        fh, fw, fl = P["board_t"] - 0.2, 5.0, 50.0
        x0, y0 = -bx2 - fw, tp - by2 - fw
        fence = Part.makeBox(fl + fw, fw, fh, V(x0, y0, z_board)).fuse(
            Part.makeBox(fw, fl + fw, fh, V(x0, y0, z_board))).removeSplitter()
        B.add("G_Stage", "Reg_Fence_print", fence, COL["print"])

    # fuso: do 608 (frente) até a ponta do eixo do motor
    shaft_tip = fy - 24.0
    coupler_y0 = shaft_tip - P["coupler_l"] / 2
    sc_y0 = edf - 7.0 - 4.0
    sc_core, sc_thr = linear_motion.t8_screw(shaft_tip - 0.5 - sc_y0, P["screw_pitch"],
                                             int(P["screw_starts"]), P["screw_threaded"])
    B.add("G_Stage", "LeadScrew_Tr8_core", moved(sc_core, 0, sc_y0, sz), COL["steel"])
    if sc_thr.Solids:
        B.add("G_Stage", "LeadScrew_Tr8_thread", moved(sc_thr, 0, sc_y0, sz), COL["steel"])
    brg = Part.makeCylinder(11.0, 7.0, V(0, edf - 7.0, sz), V(0, 1, 0)).cut(
        Part.makeCylinder(4.0, 7.0, V(0, edf - 7.0, sz), V(0, 1, 0)))
    B.add("G_Stage", "Bearing_608", brg, COL["zinc"])
    br_t = 16.0
    br_y0 = tp - br_t / 2
    B.add("G_Stage", "Nut_T8", moved(linear_motion.t8_flange_nut(), 0, br_y0, sz), COL["copper"])
    bracket = Part.makeBox(32, br_t, z_tb - (sz - 14), V(-16, br_y0, sz - 14))
    bracket = bracket.cut(Part.makeCylinder(5.3, br_t, V(0, br_y0, sz), V(0, 1, 0)))
    B.add("G_Stage", "NutBracket_print", bracket, COL["print"])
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
    B.group("G_Optics", "Óptica (Brother LU7176001)")
    B.group("G_Portal", "Berço da LSU (chapa + pilares + berços)")
    lparts, linfo = lsu_brother.brother_parts(P["scan_len"])
    lcol = dict(lsu_body=(0.22, 0.22, 0.24), steel=COL["steel"], glass=(0.55, 0.80, 0.95),
                mirror=(0.85, 0.88, 0.92), pcb=COL["pcb"], black=COL["black"], alu=COL["alu"], beam=COL["beam"],
                print=COL["print"], print2=COL["print2"], brass=(0.80, 0.65, 0.30),
                white=(0.92, 0.92, 0.88), wire_red=(0.85, 0.10, 0.10), wire_black=(0.08, 0.08, 0.08))
    z_low = None
    for nm, shp, ck, tr in lparts:
        o = B.add("G_Optics", nm, moved(shp, 0, sy, z_exit), lcol[ck], transp=tr)
        if nm == "LSU_Housing":
            o.Label = "LSU_Housing (Brother LU7176001)"
            hb = o.Shape.BoundBox
            z_low = hb.ZMin
        if nm == "LSU_Lid" and App.GuiUp:
            o.ViewObject.Visibility = False
    half = P["scan_len"] / 2
    hw, zf = linfo["hw_final"], z_exit + linfo["final_mirror"].z
    fan = poly_face([(-hw, sy - 0.3, zf), (hw, sy - 0.3, zf), (half, sy - 0.3, z_focus), (-half, sy - 0.3, z_focus)])
    B.add("G_Optics", "Beam_Fan", fan.extrude(V(0, 0.6, 0)), COL["beam"], transp=60)
    B.add("G_Optics", "Scan_Line", Part.makeBox(P["scan_len"], 0.6, 0.2, V(-half, sy - 0.3, z_focus)), COL["beam"])

    ct = P["cradle_t"]
    z_ct = z_low - P["cradle_clear"]                  # topo da chapa
    z_cb = z_ct - ct                                  # fundo da chapa = topo dos pilares
    # uma coluna impressa sob cada orelha (topo a 5°, perpendicular à tampa da LSU)
    brackets, base_holes = [], []
    for side, sgn in (("L", -1), ("R", 1)):
        cols = lsu_brother.standoffs(sgn, z_ct - z_exit, P["lsu_shim"])
        comp = Part.makeCompound([moved(c, 0, sy, z_exit) for c, _ in cols])
        brackets.append(comp)
        base_holes += [(x, sy + y) for _, (x, y) in cols]
        B.add("G_Portal", f"LSU_Standoffs_{side}_print", comp, COL["print"])
    # calços de foco (arruelas M3) entre cada orelha e o berço
    tl, tw_, tt = linfo["tab_size"]
    shims = []
    for hx, hy, hz in linfo["tab_holes"]:
        w = Part.makeCylinder(3.5, P["lsu_shim"], V(0, 0, -P["lsu_shim"])).cut(
            Part.makeCylinder(1.7, P["lsu_shim"], V(0, 0, -P["lsu_shim"])))
        w.rotate(V(0, 0, 0), V(1, 0, 0), linfo["tilt"])
        shims.append(moved(w, hx, sy + hy, z_exit + hz))
    B.add("G_Optics", "LSU_Shims", Part.makeCompound(shims), COL["zinc"])

    # pilares na lateral de fora das longarinas (a mesa larga passa entre eles):
    # frente e trás, presos por 2 M5 no rasgo de fora; insertos M5 no topo
    yb_all = [b.BoundBox for b in brackets]
    cy0 = min(b.YMin for b in yb_all) - 4.0
    cy1 = max(b.YMax for b in yb_all) + 4.0
    pl, pw = P["post_l"], P["post_wall"]
    post_y = (cy0 + 4.0, min(cy1 - 4.0, fy - ew - 2.0) - pl)
    h_p = z_cb
    pwd = P["post_w"]
    xo = xb + e / 2                                   # face de fora da longarina
    post_x = xo + pwd / 2                             # centro do pilar (insertos / chapa)
    for side, sgn in (("L", -1), ("R", 1)):
        for tag, py0 in zip("FB", post_y):
            x0 = xo if sgn > 0 else -xo - pwd
            post = Part.makeBox(pwd, pl, h_p, V(x0, py0, 0))
            # janela aberta para fora (acesso aos M5), teto de 12 mm p/ os insertos
            wx0 = x0 + pw if sgn > 0 else x0
            post = post.cut(Part.makeBox(pwd - pw, pl - 2 * pw, h_p - 3.0 - 12.0, V(wx0, py0 + pw, 3.0)))
            for yy in (py0 + 10.0, py0 + pl - 10.0):
                post = post.cut(Part.makeCylinder(2.75, pw, V(sgn * xo, yy, e / 2), V(sgn, 0, 0)))
                fix.append(fasteners.slot_screw_washer(V(sgn * xo, yy, e / 2), V(sgn, 0, 0), V(0, 1, 0),
                                                       12.0, pw))
                post = post.cut(Part.makeCylinder(3.2, 10.0, V(sgn * post_x, yy, z_cb - 10.0)))   # inserto M5
            B.add("G_Portal", f"Post_{side}{tag}_print", post.removeSplitter(), COL["print"])
    cw = max(b.XMax for b in yb_all) + 4.0
    plate = Part.makeBox(2 * cw, cy1 - cy0, ct, V(-cw, cy0, z_cb))
    plate = plate.cut(Part.makeBox(P["scan_len"] + 20, 10, ct, V(-(P["scan_len"] + 20) / 2, sy - 5, z_cb)))
    for sgn in (-1, 1):
        for py0 in post_y:
            for yy in (py0 + 10.0, py0 + pl - 10.0):
                plate = plate.cut(Part.makeCylinder(2.75, ct, V(sgn * post_x, yy, z_cb)))
    for x, y in base_holes:
        plate = plate.cut(Part.makeCylinder(1.7, ct, V(x, y, z_cb)))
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
    B.add("G_Portal", "LSU_Cradle", plate, COL["alu"])

    # ================= Fixações =================
    B.group("G_Fix", "Fixações")
    B.add("G_Fix", f"Fix_M5x12_DIN912_x{len(fix)}", Part.makeCompound([f[0] for f in fix]), COL["black"])
    B.add("G_Fix", f"Fix_TNut_M5_x{len(fix)}", Part.makeCompound([f[1] for f in fix]), COL["steel"])
    B.add("G_Fix", f"Fix_Washer_M5_x{len(fix)}", Part.makeCompound([f[2] for f in fix]), COL["zinc"])

    # ================= Mesa móvel (arrastável em Y) =================
    mov = doc.addObject("App::Part", "Mesa_Movel")
    mov.Label = "Mesa móvel (arraste em Y)"
    B.groups["G_Stage"].addObject(mov)
    for o in list(B.groups["G_Stage"].Group):
        if o.Name.startswith(("LM8LUU_", "Table", "PCB_Board", "Nut_T8", "NutBracket", "Reg_")):
            B.groups["G_Stage"].removeObject(o)
            mov.addObject(o)
    for prop, val in (("CursoMin", tp_min - tp), ("CursoMax", tp_max - tp)):
        mov.addProperty("App::PropertyFloat", prop, "Curso", "deslocamento Y válido (mm)")
        setattr(mov, prop, val)

    # ================= BOM: o que não está modelado =================
    bom.write_extras(doc, [
        ("Parafuso M3x12 DIN 912", "Fixação", "", 8, "blocos LM8LUU -> mesa"),
        ("Porca M3", "Fixação", "", 8, "blocos LM8LUU -> mesa"),
        ("Arruela M3 DIN 125", "Fixação", "", 8, "blocos LM8LUU: sob a porca, no plástico"),
        ("Parafuso M3x16 DIN 912", "Fixação", "", 4, "porca T8 -> suporte"),
        ("Porca M3", "Fixação", "", 4, "porca T8 -> suporte"),
        ("Arruela M3 DIN 125", "Fixação", "", 4, "suporte da porca T8: sob a porca, no plástico"),
        ("Parafuso M3x10 DIN 912", "Fixação", "", 2, "esquadro de registro -> mesa (macho M3)"),
        ("Arruela M3 DIN 125", "Fixação", "", 2, "esquadro de registro: sob a cabeça"),
        ("Parafuso M5x10 DIN 912", "Fixação", "", 8, "chapa do berço -> pilares"),
        ("Inserto roscado M5 (heat-set)", "Fixação", "", 8, "topo dos pilares"),
        ("Parafuso M3x10 DIN 912", "Fixação", "", 6, "colunas da LSU -> chapa (por baixo)"),
        ("Parafuso M3x10 DIN 912", "Fixação", "", 6, "orelhas da LSU -> colunas (no lugar dos Taptite M3x6)"),
        ("Inserto roscado M3 (heat-set)", "Fixação", "", 12, "colunas da LSU (6 no topo, 6 na base)"),
        ("Arruela M3 (calço de foco, sortidas)", "Fixação", "", 18, "ajuste de foco: calços sob as orelhas"),
        ("Parafuso M3x8 DIN 912", "Fixação", "", 2, "micro chave -> cabeceira"),
        ("Pasta térmica (não condutiva)", "Outros", "", 1, "diodo 405: módulo -> sela"),
        ("Fio de silicone 26 AWG, vermelho e preto", "Outros", "", 1, "diodo 405: ~15 cm de cada (pinos -> J1)"),
        ("Cabo 4 vias blindado ~0,2 mm² (alimentação, GND, EN, MOD)", "Outros", "", 1,
         "diodo 405: driver -> eletrônica principal, malha no GND do driver; comprimento conforme montagem"),
        ("Terminais crimpáveis JST-PH e JST-XH", "Outros", "", 1, "kit; 2 PH + 4 XH"),
        ("Anel de trava Ø8 com parafuso (shaft collar)", "Transmissão", "", 2,
         "fuso, um de cada lado do 608: segura o empuxo nos dois sentidos"),
    ] + ([
        ("Cabo blindado 3 vias ~0,2 mm², ~0,6 m", "Outros", "", 1,
         "monitor de potência: placa do TIA -> Pico (3V3, GND, saída -> ADC)"),
        ("Resistores e capacitores 0805/PTH sortidos (TIA)", "Outros", "", 1,
         "monitor de potência: Rf 10–47 kΩ, Cf 10–100 pF, filtro RC, desacoplamento 100 nF"),
    ] if P["beam_mon"] else []))

    # ================= Parâmetros =================
    sh = doc.addObject("Spreadsheet::Sheet", "Params")
    derived = dict(frame_x=fx, frame_y=fy, scan_y=sy, z_rod=z_rod, z_table=z_tb, z_focus=z_focus,
                   z_lsu_exit=z_exit, z_lsu_low=z_low, z_cradle_top=z_ct, post_h=h_p,
                   travel_min=tp_min, travel_max=tp_max)
    sh.set("A1", "Parâmetro"); sh.set("B1", "Valor (mm)")
    for row, (k, v) in enumerate(list(P.items()) + [("--derivados--", "")] + list(derived.items()), start=2):
        sh.set(f"A{row}", str(k))
        sh.set(f"B{row}", "" if v == "" else ("'" + v if isinstance(v, str) else str(round(float(v), 2))))

    doc.recompute()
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
