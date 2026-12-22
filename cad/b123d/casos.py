"""Casos de conferência FreeCAD × build123d: {módulo: {caso: expressão}}.

A mesma expressão roda nos dois lados, com `m` = módulo da peça, `P`, `g` (mvp_params),
`BR`, `Z0` (cotas de parts/lsu_brother) e `V` (Vector);
`F` = mesa.furos(P, g).
Os argumentos são os da montagem (cad/gen_mvp.py); funções fora dela têm um caso representativo.
"""
CASOS = {
    "profiles": {
        "face": "m.profile_2020_face()",
        "extrusion_y": "m.extrusion_2020(g['fy'], 'Y')",
        "extrusion_x": "m.extrusion_2020(100.0, 'X')",
        "extrusion_z": "m.extrusion_2020(100.0, 'Z')",
        "brace": "m.brace_2020((0, 0, 0), (1, 0, 0), (0, 0, 1), 80.0)",
    },
    "fasteners": {
        "corner_bracket": "m.corner_bracket_2020()",
        "tnut_Ay": "m.tnut_m5('y', 'A', 10.0)", "tnut_Ax": "m.tnut_m5('x', 'A', 10.0)",
        "tnut_Bz": "m.tnut_m5('z', 'B', 10.0)", "tnut_Bx": "m.tnut_m5('x', 'B', 10.0)",
        "iso7380": "m.iso7380_m5(8.0)", "corner_joint": "m.corner_joint_2020('y', 'z')",
        "depth": "m.check_screw_depth()",
        "din912_m5": "m.din912_m5(12.0)", "din912_m3": "m.din912(3.0, 10.0)", "din7991": "m.din7991(3.0, 8.0)",
        "csk": "m.countersink_cut(V(1, 2, 3), 3.0)", "csk_slot": "m.countersink_cut(V(1, 2, 3), 3.0, 2.0)",
        "slot_screw": "m.slot_screw(V(5, 6, 7), V(1, 0, 0), V(0, 1, 0), 10.0)",
        "slot_screw_912": "m.slot_screw(V(5, 6, 7), V(0, 0, 1), V(0, 1, 0), 12.0, 'din912', 6.0)",
        "slot_screw_washer": "m.slot_screw_washer(V(5, 6, 7), V(-1, 0, 0), V(0, 1, 0), 12.0, 3.0)",
        "brace_end_bolt": "m.brace_end_bolt((0, 0, 0), (0, 0, 1), (0, 1, 0))",
        "brace_plates": "m.brace_plates((0, 0, 0), (1, 0, 0), (0, 0, 1), 80.0, (0, 1, 0))",
        "printed_gusset": "m.printed_gusset((0, 0, 0), (1, 0, 0), (0, 0, 1))",
        "washer_m3": "m.washer_din125(3.0)", "washer_m5": "m.washer_din125(5.0)", "nut_m3": "m.nut_din934(3.0)",
    },
    "pe_perfil": {
        "pe": "m.pe(folga=P['profile_foot_clearance'], altura=P['pad_h'])",
        "borracha": "m.borracha(altura=P['pad_h'])", "parts": "m.parts()",
    },
    "motors": {"nema17": "m.nema17(P['nema_l'])"},
    "linear_motion": {
        "mgn12_rail": "m.mgn12_rail(200.0)", "mgn12h": "m.mgn12h_carriage()",
        "rod": "m.smooth_rod(g['fy'])", "lm8uu": "m.lm8uu()", "sk8": "m.sk8()",
        "block": "m.lm8uu_block_print(12.0, 13.0, insert=(2.0, 6.0))",
        "pillow_L": "m.lm8uu_pillow_print(P['blk_above'], length=P['blk_len'], width=P['blk_w'], flange_w=P['blk_flange_w'], "
                    "holes=[(x, y) for x in (-9.0, 9.0) for y in (-18.0, 18.0)], ext_back=P['blk_ext_back'], keel=P['blk_keel'], "
                    "slit=P['blk_slit'], head_side=1, insert=(P['insert_m3_r'], P['insert_m3_d']))",
        "pillow_R": "m.lm8uu_pillow_print(P['blk_above'], length=P['blk_len'], width=P['blk_w'], flange_w=P['blk_flange_w'], "
                    "holes=[(x, y) for x in (-9.0, 9.0) for y in (-18.0, 18.0)], ext_back=P['blk_ext_back'], keel=P['blk_keel'], "
                    "slit=P['blk_slit'], head_side=-1, insert=(P['insert_m3_r'], P['insert_m3_d']))",
        "clamp_L": "m.lm8uu_clamp_hardware(keel=P['blk_keel'], slit=P['blk_slit'], head_side=1)",
        "clamp_R": "m.lm8uu_clamp_hardware(keel=P['blk_keel'], slit=P['blk_slit'], head_side=-1)",
        "nut_bracket": "m.t8_nut_bracket_print(P['blk_above'] + g['z_rod'] - g['sz'])",
        "nut_bracket_montagem": "m.t8_nut_bracket_print(g['z_tb'] - g['sz'], depth=F['br_t'], holes=F['br_holes'], "
                                "top_ext=F['br_ext'], boss_r=13.3, insert=(P['insert_m3_r'], P['insert_m3_d']))",
        "pillow_montagem": "[m.lm8uu_pillow_print(P['blk_above'], length=P['blk_len'], width=P['blk_w'], flange_w=P['blk_flange_w'], "
                           "holes=F['blk_holes'], ext_back=P['blk_ext_back'], keel=P['blk_keel'], slit=P['blk_slit'], head_side=h, "
                           "insert=(P['insert_m3_r'], P['insert_m3_d'])) for h in (1, -1)]",
        "screw_curto": "m.t8_screw(20.0, 2.0, 1, True)", "screw_liso": "m.t8_screw(100.0, threaded=False)",
        "screw_4": "m.t8_screw(20.0, 2.0, 4, True)",
        "screw": "m.t8_screw(g['fy'] - 23.5, P['screw_pitch'], int(P['screw_starts']), P['screw_threaded'])",
        "nut": "m.t8_flange_nut()", "coupler": "m.coupler_5x8(P['coupler_l'], P['coupler_d'])", "kp08": "m.kp08()",
    },
    "biblioteca": {"parts": "m.parts()"},
    "ld405": {
        "din912": "m.din912(8.0)", "din7984": "m.din7984(8.0)", "din7985": "m.din7985(6.0)", "st_pan": "m.st_pan(6.0)",
        "grub": "m.grub_nylon()", "washer": "m.washer()", "nut_thin": "m.nut_thin()", "insert": "m.insert_m3()",
        "spring": "m.spring()",
        "route": "m.route([V(0, 0, 0), V(10, 0, 0), V(10, 10, 0), V(10, 10, 10)], 0.6)",
        "beam": "m.beam(dict(BR, **m.LD), Z0)",
    },
    "lsu_brother": {
        "optica": "m.optica(g['lsu_d'])",
        "brother_parts": "m.brother_parts(P['scan_len'], g['lsu_d'])",
        "bracket_L": "m.bracket(-1, -20.0, 2.0)", "bracket_R": "m.bracket(1, -20.0, 2.0)",
        "standoffs_L": "m.standoffs(-1, -20.0, 2.0)", "standoffs_R": "m.standoffs(1, -20.0, 2.0)",
    },
    "berco": {"referencias": "m.referencias_lsu(P, g)", "parts": "m.parts()",
              "parts_colunas": "m.parts(dict(cap_col_w=20.0, cap_mid_w=30.0, post_back=False))"},
    "beam_monitor": {"parts": "m.parts()", "face_z": "m.face_z()"},
    "focus_pointer": {"window": "m.window()", "parts": "m.parts()"},
    "mesa": {"furos": "m.furos(P, g)", "mesa": "m.mesa(P, g)"},
    "cabeceira": {
        "furos_motor": "m.furos_motor(g['sz'])",
        "frente": "m.cabeceira(P, g, True)", "tras": "m.cabeceira(P, g, False)",
        "micro_chave": "m.micro_chave(g)", "parts": "m.parts()",
        "solid": "m.parts(dict(end_style='solid'))",
    },
}


def achatar(r, eh_forma, eh_vetor):
    """Resultado -> lista plana de ('forma', s) | ('num', x) | ('txt', s), na ordem de retorno."""
    if r is None:
        return [("txt", "None")]
    if eh_forma(r):
        return [("forma", r)]
    if eh_vetor(r):
        return [("num", float(c)) for c in r]
    if isinstance(r, str):
        return [("txt", r)]
    if isinstance(r, (bool, int, float)):
        return [("num", float(r))]
    if isinstance(r, dict):
        return [t for k, v in r.items() for t in [("txt", str(k))] + achatar(v, eh_forma, eh_vetor)]
    return [t for v in r for t in achatar(v, eh_forma, eh_vetor)]
