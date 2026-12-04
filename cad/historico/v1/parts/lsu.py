"""Unidade laser (LSU) típica de impressora laser A4 monocromática compacta
(classe HP P1102 / Canon LBP6000 / Brother HL-1110).

Medidas ESTIMADAS para um modelo de exemplo — conferir com a doadora.
Arranjo clássico: diodo -> colimador -> lente cilíndrica -> polígono (4 faces)
-> lente f-theta -> espelho dobrador 45° -> janela no fundo. Sensor BD no início
da linha (espelho pequeno -> placa do BD na parede lateral).

Frame local: X ao longo da varredura (centro em 0), Y = 0 na linha de saída do
feixe (frente em -exit, fundo em depth - exit), Z = 0 no fundo da carcaça.
"""
import math

import FreeCAD as App
import Part

from ._util import placed, poly_face

V = App.Vector

LSU = dict(
    width=220.0, depth=130.0, height=45.0,   # carcaça (sem tampa)
    exit=20.0,                               # frente da carcaça -> linha de saída
    wall=2.5, floor=3.0, lid_t=0.8,
    beam_z=14.0,                             # altura do feixe dentro da carcaça
    poly_y=80.0, poly_side=20.0, poly_h=3.0, # polígono de 4 faces (lado 20)
    rotor_d=28.0, rotor_h=7.0,
    lens_y=(24.0, 40.0), lens_w=140.0, lens_h=12.0,
    ld_x=80.0, ld_y=81.0,                    # diodo: emite para -X, rumo ao polígono
    window_w=210.0,
)


def _arc(p1, p2, p3):
    return Part.Arc(V(*p1), V(*p2), V(*p3)).toShape()


def lsu_parts(scan_len, focus, d=None):
    """Retorna [(nome, shape, cor, transparência)] no frame local.
    scan_len: largura usada da linha; focus: fundo da carcaça -> plano focal."""
    d = dict(LSU, **(d or {}))
    W, D, H, ex = d["width"], d["depth"], d["height"], d["exit"]
    wl, fl, bz = d["wall"], d["floor"], d["beam_z"]
    y0, y1 = -ex, D - ex
    out = []

    # --- carcaça (bandeja plástica aberta em cima) + tampa metálica ---
    tray = Part.makeBox(W, D, H, V(-W / 2, y0, 0))
    tray = tray.cut(Part.makeBox(W - 2 * wl, D - 2 * wl, H, V(-W / 2 + wl, y0 + wl, fl)))
    tray = tray.cut(Part.makeBox(d["window_w"], 8.0, fl, V(-d["window_w"] / 2, -4.0, 0)))  # janela
    # 3 ressaltos com furo M3 (presos ao berço por baixo)
    bosses = [(-W / 2 + 12, 12.0), (W / 2 - 12, 12.0), (0.0, y1 - 12)]
    for bx, by in bosses:
        tray = tray.fuse(Part.makeCylinder(4.5, 6.0, V(bx, by, fl)))
        tray = tray.cut(Part.makeCylinder(1.4, 6.0 + fl, V(bx, by, 0)))
    out.append(("LSU_Housing", tray.removeSplitter(), "lsu_body", 0))
    out.append(("LSU_Lid", Part.makeBox(W, D, d["lid_t"], V(-W / 2, y0, H)), "steel", 75))
    out.append(("LSU_Window", Part.makeBox(d["window_w"] - 2, 7.0, 1.5, V(-d["window_w"] / 2 + 1, -3.5, 0.75)),
                "glass", 60))

    # --- espelho dobrador 45°: feixe vindo de +Y (andando em -Y) desce em -Z ---
    a, b = V(1, 0, 0), V(0, 1, 1) * (1 / math.sqrt(2))
    c = a.cross(b)
    mir = Part.makeBox(200.0, 14.0, 2.0, V(-100.0, -7.0, 0.0))
    out.append(("LSU_FoldMirror", placed(mir, V(0, 0, bz), a, b, c), "mirror", 0))
    # apoios do espelho
    for sx in (-1, 1):
        out.append((f"LSU_MirrorClip_{'L' if sx < 0 else 'R'}",
                    Part.makeBox(4.0, 14.0, bz + 6 - fl, V(sx * 102 - 2, -5.0, fl)), "lsu_body", 0))

    # --- lente f-theta (plástica): perfil menisco extrudado ---
    ly0, ly1 = d["lens_y"]
    hw = d["lens_w"] / 2
    front = _arc((-hw, ly0 + 3), (0, ly0), (hw, ly0 + 3))
    back = _arc((-hw, ly1), (0, ly1 - 4), (hw, ly1))
    side_l = Part.makeLine(V(-hw, ly0 + 3, 0), V(-hw, ly1, 0))
    side_r = Part.makeLine(V(hw, ly0 + 3, 0), V(hw, ly1, 0))
    wire = Part.Wire(Part.__sortEdges__([front, side_r, back, side_l]))
    lens = Part.Face(wire).extrude(V(0, 0, d["lens_h"]))
    lens.translate(V(0, 0, bz - d["lens_h"] / 2))
    for sx in (-1, 1):   # pés da lente
        lens = lens.fuse(Part.makeBox(10.0, ly1 - ly0, bz - d["lens_h"] / 2 - fl,
                                      V(sx * (hw + 5) - 5, ly0, fl)))
    out.append(("LSU_FTheta", lens.removeSplitter(), "glass", 40))

    # --- motor do polígono: placa + rotor + polígono de 4 faces ---
    py = d["poly_y"]
    out.append(("LSU_MotorPCB", Part.makeBox(60.0, D - wl - (py - 28) - ex, 1.6,
                                             V(-30.0, py - 28, fl)), "pcb", 0))
    z_r = fl + 1.6
    out.append(("LSU_PolygonMotor", Part.makeCylinder(d["rotor_d"] / 2, d["rotor_h"], V(0, py, z_r)), "black", 0))
    s = d["poly_side"] / 2
    sq = poly_face([(s * math.cos(math.radians(45 + 90 * k)) * math.sqrt(2),
                     s * math.sin(math.radians(45 + 90 * k)) * math.sqrt(2), 0) for k in range(4)])
    poly = sq.extrude(V(0, 0, d["poly_h"]))
    poly.translate(V(0, py, bz - d["poly_h"] / 2))
    out.append(("LSU_Polygon", poly, "mirror", 0))

    # --- fonte: diodo 405 nm (troca do 780 nm) em suporte com colimador ---
    lx, ly = d["ld_x"], d["ld_y"]
    hold = Part.makeCylinder(7.0, 20.0, V(lx, ly, bz), V(1, 0, 0))
    hold = hold.cut(Part.makeCylinder(3.0, 20.0, V(lx, ly, bz), V(1, 0, 0)))
    hold = hold.fuse(Part.makeBox(20.0, 14.0, bz - 7 - fl, V(lx, ly - 7, fl)))
    out.append(("LSU_LaserHolder", hold.removeSplitter(), "alu", 0))
    out.append(("LSU_Laser405", Part.makeCylinder(2.8, 6.0, V(lx + 14, ly, bz), V(1, 0, 0)), "beam", 0))
    out.append(("LSU_Collimator", Part.makeCylinder(3.0, 4.0, V(lx + 1, ly, bz), V(1, 0, 0)), "glass", 40))
    # lente cilíndrica (foca em Y sobre a face do polígono)
    out.append(("LSU_CylLens", Part.makeBox(3.0, 12.0, 10.0, V(40.0, ly - 6, bz - 5)), "glass", 40))
    # placa do driver do laser, na parede lateral de fora
    out.append(("LSU_LaserPCB", Part.makeBox(1.6, 55.0, 35.0, V(W / 2, py - 25, 4.0)), "pcb", 0))

    # --- sensor BD (início da linha): espelhinho + placa na parede esquerda ---
    bd = Part.makeBox(8.0, 1.5, 8.0, V(-4.0, -0.75, -4.0))
    bd.rotate(V(0, 0, 0), V(0, 0, 1), -45)
    bd.translate(V(-96.0, 12.0, bz))
    out.append(("LSU_BD_Mirror", bd, "mirror", 0))
    out.append(("LSU_BD_PCB", Part.makeBox(1.6, 22.0, 18.0, V(-W / 2 + wl, 2.0, fl + 2)), "pcb", 0))

    # --- feixe (só visual): diodo -> polígono -> leque horizontal -> espelho -> placa ---
    poly_pt = V(0, py, bz)
    path_in = lx - s                                   # diodo até a face do polígono
    out.append(("Beam_In", Part.makeCylinder(0.5, path_in, V(lx, ly, bz), V(-1, 0, 0)), "beam", 30))
    # semi-largura do leque no espelho: raios divergem do polígono até o plano focal
    L_tot = py + bz + focus
    hw_m = scan_len / 2 * py / L_tot
    fan_h = poly_face([(0, py, bz), (-hw_m, 0, bz), (hw_m, 0, bz)]).extrude(V(0, 0, 0.4))
    fan_h.translate(V(0, 0, -0.2))
    out.append(("Beam_Fan_H", fan_h, "beam", 60))
    return out, dict(hw_mirror=hw_m, beam_z=bz, bosses=bosses)
