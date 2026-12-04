"""Monitor de potência fixo: BPW34 sob o berço da LSU, na ponta da linha de varredura.

A LSU varre ~216 mm, mas a placa usa só os 150 mm do centro. O rasgo do berço deixa o feixe
passar um pouco além disso; nessa sobra, fora da placa, fica um BPW34 virado para cima, preso
num bloco impresso parafusado por baixo da chapa do berço. A mesa passa por baixo dele.

Em cada linha (ou a cada N linhas) o firmware acende o laser só no trecho em que o feixe cruza
o sensor (o instante vem do BD). O pulso dura poucos µs, então a leitura não é por multímetro:
um amplificador de transimpedância (MCP6022) numa plaquinha dentro do bloco transforma a
corrente em tensão, com um filtro que alarga o pulso, e o Pico soma as amostras do ADC. Como a
velocidade do ponto é constante, a área do pulso é proporcional à potência. Uso: monitorar a
potência durante a exposição, compensar o envelhecimento do diodo e abortar se cair.

Limite: o sensor fica fora do plano focal (o feixe chega maior, o que ajuda a não saturar) e
só vê a ponta da linha.

Referencial local: x absoluto da máquina, y = 0 na linha de varredura, z = 0 no fundo da
chapa do berço (z negativo para baixo). `h` é a altura do bloco (fundo da chapa -> fundo do
bloco), calculada no gen_mvp a partir da mesa.
"""
import FreeCAD as App
import Part

from .ld405 import din912

V = App.Vector

BM = dict(
    x_c=81.0,                              # centro do sensor (fora da placa, dentro do rasgo)
    x_in=76.5, x_out=109.5, half_y=15.5,   # bloco: face interna (não pode sombrear a placa), externa, ±Y
    h=8.5,                                 # altura do bloco (sobrescrito pelo gen_mvp)
    floor=3.3,                             # fundo do bolso do sensor: 1,3 mm acima do canal dos terminais
    body=(4.3, 5.4, 3.2),                  # BPW34 girado: terminais ao longo de Y
    active=2.65, pocket_clear=0.2,
    lead_pitch=5.08, lead=(0.5, 0.4),
    diff=(6.0, 1.0), diff_clear=0.2,       # difusor de PTFE: lado, espessura
    groove=(1.2, 2.0),                     # canal dos terminais por baixo: largura, profundidade
    board=(84.6, 101.4, 8.4, 1.6),         # placa do TIA: x0, x1, ±y, espessura (embutida por baixo)
    cavity=(87.0, 99.0, 6.0, 5.5),         # cavidade dos componentes: x0, x1, ±y, altura
    dip=(88.0, 6.35, 9.8, 3.3),            # MCP6022 DIP-8: x0, largura (X), comprimento (Y), altura
    cable_d=3.5, cable_ch=4.5, cable_x0=95.5, cable_show=25.0,
    # M3 x 8 na chapa (rosca M3), fora da placa embutida (±8,4) e a ≥ 1,2 mm de toda face
    screws=((80.9, -11.0), (80.9, 11.0), (105.0, -11.0), (105.0, 11.0)),
    screw_cb=(6.4, 3.2),                   # rebaixo da cabeça (sem arruela): Ø, profundidade
    board_screws=((87.5, -7.15), (98.8, 7.15)),                           # M2 x 6 DIN 912 no plástico
)


def _box(x0, x1, y0, y1, z0, z1):
    return Part.makeBox(x1 - x0, y1 - y0, z1 - z0, V(x0, y0, z0))


def _flip(sh, x, y, z):
    """Ferragem de ld405 (cabeça para cima, corpo para -Z) virada para entrar por baixo."""
    s = sh.copy()
    s.rotate(V(0, 0, 0), V(1, 0, 0), 180)
    s.translate(V(x, y, z))
    return s


def face_z(d=BM):
    """Altura da face do sensor no referencial local (negativa: abaixo da chapa)."""
    return -d["h"] + d["floor"] + d["body"][2]


def parts(d=None):
    """Lista de (nome, forma, chave de cor) no referencial local."""
    d = dict(BM, **(d or {}))
    xc, xi, xo, hy, h = d["x_c"], d["x_in"], d["x_out"], d["half_y"], d["h"]
    zb = -h
    bx, by, bz = d["body"]
    pc = d["pocket_clear"]
    fz = face_z(d)
    ds, dt = d["diff"]
    r = ds / 2 + d["diff_clear"]
    ly = d["lead_pitch"] / 2
    gw, gd = d["groove"]
    b0, b1, bhy, bt = d["board"]
    c0, c1, chy, ch = d["cavity"]

    blk = _box(xi, xo, -hy, hy, zb, 0)
    blk = blk.cut(_box(xc - bx / 2 - pc, xc + bx / 2 + pc, -by / 2 - pc, by / 2 + pc, zb + d["floor"], 0))
    blk = blk.cut(_box(xc - r, xc + r, -r, r, fz, 0))                    # rebaixo do difusor
    blk = blk.cut(_box(xi - 1.0, xc, -r, r, fz + dt, 0))                 # janela do feixe (vem inclinado de -X)
    for sgn in (-1, 1):
        y = sgn * ly
        blk = blk.cut(Part.makeCylinder(0.5, d["floor"], V(xc, y, zb)))
        blk = blk.cut(_box(xc - gw / 2, c0 + 0.5, y - gw / 2, y + gw / 2, zb, zb + gd))
    blk = blk.cut(_box(b0, b1, -bhy, bhy, zb, zb + bt))                  # placa embutida
    blk = blk.cut(_box(c0, c1, -chy, chy, zb, zb + ch))                  # cavidade dos componentes
    for x, y in d["board_screws"]:                    # ressalto em volta do piloto do M2: sem ele a
        blk = blk.fuse(Part.makeCylinder(0.85 + 1.3, ch - bt, V(x, y, zb + bt)).common(   # parede até a cavidade era 0,3 mm
            _box(xi, xo, -hy, hy, zb + bt, zb + ch)))
    cw = d["cable_ch"]
    blk = blk.cut(_box(d["cable_x0"], xo, -cw / 2, cw / 2, zb + bt, zb + bt + cw))
    cbd, cbh = d["screw_cb"]
    for x, y in d["screws"]:
        blk = blk.cut(Part.makeCylinder(1.7, h, V(x, y, zb)))
        blk = blk.cut(Part.makeCylinder(cbd / 2, cbh, V(x, y, zb)))
    for x, y in d["board_screws"]:
        blk = blk.cut(Part.makeCylinder(0.85, 7.0, V(x, y, zb)))
    blk = blk.removeSplitter()

    # BPW34 com terminais: descem pelo fundo, correm no canal e descem na placa
    body = _box(xc - bx / 2, xc + bx / 2, -by / 2, by / 2, zb + d["floor"], fz)
    a = d["active"] / 2
    active = _box(xc - a, xc + a, -a, a, fz - 0.05, fz)
    body = body.cut(active)
    lw, lt = d["lead"]
    zl = zb + bt                                                         # terminais correm logo acima da placa
    leads = []
    for sgn in (-1, 1):
        y = sgn * ly
        leads.append(_box(xc - lw / 2, xc + lw / 2, y - lt / 2, y + lt / 2, zl, zb + d["floor"]))
        leads.append(_box(xc - lw / 2, c0 + 0.5 + lw / 2, y - lw / 2, y + lw / 2, zl, zl + lt))
        leads.append(_box(c0 + 0.5 - lw / 2, c0 + 0.5 + lw / 2, y - lt / 2, y + lt / 2, zb, zl))
    pd = Part.makeCompound([body] + leads)

    diff = _box(xc - ds / 2, xc + ds / 2, -ds / 2, ds / 2, fz, fz + dt)

    # placa do TIA (furos dos terminais e dos parafusos) e o MCP6022
    board = _box(b0, b1, -bhy, bhy, zb, zb + bt)
    for sgn in (-1, 1):
        board = board.cut(Part.makeCylinder(0.5, bt, V(c0 + 0.5, sgn * ly, zb)))
    for x, y in d["board_screws"]:
        board = board.cut(Part.makeCylinder(1.15, bt, V(x, y, zb)))
    dx0, dw, dl, dh = d["dip"]
    chip = _box(dx0, dx0 + dw, -dl / 2, dl / 2, zb + bt, zb + bt + dh)

    cr = d["cable_d"] / 2
    zc = zb + bt + cr + 0.1
    cable = Part.makeCylinder(cr, xo + d["cable_show"] - d["cable_x0"], V(d["cable_x0"], 0, zc), V(1, 0, 0))

    scr = [_flip(din912(8.0), x, y, zb + cbh) for x, y in d["screws"]]
    bscr = [_flip(din912(6.0, 2.0, 3.8, 2.0, 1.5), x, y, zb) for x, y in d["board_screws"]]

    return [
        ("BeamMon_Block_print", blk, "black"),
        ("BeamMon_BPW34", pd, "steel"),
        ("BeamMon_Active", active, "pcb"),
        ("BeamMon_Diffuser", diff, "white"),
        ("BeamMon_TIA_PCB", board, "green"),
        ("BeamMon_TIA_Opamp", chip, "black"),
        ("BeamMon_Cable", cable, "black"),
        ("BeamMon_Scr_M3x8_DIN912", Part.makeCompound(scr), "steel"),
        ("BeamMon_Scr_M2x6_DIN912", Part.makeCompound(bscr), "steel"),
    ]
