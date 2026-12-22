"""Parâmetros da v2 MVP (dict P) e as cotas derivadas deles.

Mude números aqui; o cad/gen_mvp.py monta a máquina e as peças em cad/parts/ recebem P e
derivadas(P). Eixos: X = varredura, Y = curso da mesa (frente = 0), Z = para cima.
"""
import math

P = dict(
    # --- placa / mesa ---
    board_x=150.0, board_y=150.0, board_t=1.6,
    table_x=165.0, table_y=160.0, table_t=3.0,     # mesa em alumínio 3 mm (5052/6061) (esquadro à esquerda)
    travel_margin=10.0, end_clear=2.0,
    laser_shift=5.0,          # laser vai isto para trás e o carro (blocos LM8LUU, suporte da porca, mesa) isto para frente
    # --- base ---
    ext=20.0,
    xb=80.0,                  # ±X do centro das longarinas (largura externa = 2·xb + 20)
    rod_x=50.0,
    brg_len=45.0,             # LM8LUU
    blk_len=49.0, blk_w=28.0,  # bloco: largura com 2,5 mm de parede em volta dos insertos M3
    blk_keel=18.5,            # bloco: do eixo do varão até o fundo da quilha do aperto (3 M3 atravessam a quilha)
    blk_slit=2.0,             # bloco: fenda de aperto em baixo (os 3 M3 fecham ela sobre o LM8LUU)
    blk_flange_w=28.0,        # bloco: aba de apoio sob a mesa (X); = blk_w, os insertos ficam dentro
    blk_ext_back=4.0,         # bloco alongado só para trás: no fim do curso para a 2 mm da cabeceira e aciona a micro chave
    blk_hole_y=18.0,          # bloco: insertos em y = ±isto (base mais longa contra o balanço da mesa)
    blk_above=13.0,           # eixo do varão -> fundo da mesa
    motor_table_clear=3.0,    # topo do NEMA17 -> fundo da mesa, mínimo (varões arredondam para cima: mesa em z 47)
    insert_m3_r=2.0, insert_m3_d=6.0,   # inserto M3 x 5,7 (heat-set): raio do furo, profundidade
    end_d_front=15.0,         # cabeceira da frente: profundidade (608 de 7 mm + micro chave; FEM: >= 14)
    end_d_back=16.0,          # cabeceira de trás: profundidade (FEM: >= 14; o acoplador avança para dentro)
    back_extra=4.0,           # perfil +4 mm atrás: folga acoplador -> suporte da porca no fim do curso
    motor_flange=11.0,        # plástico entre o fundo do rebaixo dos M3 e a face do motor
    motor_grow_bot=0.0,       # bloco do motor cresce embaixo (0: rente às longarinas; parede de 2,65 mm sob o rebaixo)
    motor_grow_top=0.0,       # e em cima (0: rente ao topo da cabeceira; parede de 2,35 mm sobre o rebaixo)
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
    hub_r=16.0,               # esqueleto: meia largura do cubo do 608 no topo (frente)
    hub_flare=7.5,            # cubo: alarga isto embaixo (flancos inclinados como o bloco do motor)
    motor_hw=24.0,            # esqueleto: meia largura do bloco do motor (trás)
    wing_h=12.0,
    wing_tip_r=2.0,           # raio das quinas nas pontas das abas e dos pés
    motor_ramp=3.0,           # bloco do motor: rampa de 1:3 nas pontas do crescimento (em vez de degrau)              # altura da aba sobre a longarina (M5x12, cabeça em rebaixo)
    # --- fuso / motor ---
    motor_lift=1.0,           # base do NEMA17 isto acima da face de baixo das longarinas (define o eixo do fuso)
    screw_pitch=2.0, screw_starts=1, screw_threaded=True,
    nema_l=40.0, coupler_l=25.0, coupler_d=19.0,
    # --- óptica: Brother LU7176001 (ver parts/lsu_brother.py) ---
    scan_len=150.0,           # largura útil da linha (centro dos ~216 mm da LSU)
    lsu_focus=18.2,           # boca da janela -> plano focal com o espelho final da Brother (medido no manual, ±15%)
    lsu_fm_shift=0.0,         # espelho final deslizado ao longo do feixe que chega (+ = para o fundo):
                              # o foco desce ~0,7 mm e a linha recua ~1 mm por mm (lsu_brother.optica)
    lsu_shim=2.0,             # calço nominal sob cada orelha (foco: tira/põe arruelas)
    # --- berço da LSU ---
    cradle_t=3.0,             # chapa de alumínio
    cradle_clear=2.0,         # ponto mais baixo da LSU -> topo da chapa
    post_back=True,           # pilares de trás (False: só os 2 da frente seguram a chapa)
    cap_mid_w=0.0,            # coluna central: a cabeceira do motor sobe até a chapa (0 = sem)
    cap_col_w=0.0, cap_col_l=24.0,    # coluna que sai da cabeceira do motor, por fora das longarinas, até a chapa
    post_l=32.0, post_w=20.0, post_wall=3.0,   # pilares impressos na lateral de fora das longarinas
    post_side=2.0, post_top=4.0,  # pilar em casca: paredes laterais / tampo (insertos em ressaltos Ø11)
    # --- extras ---
    feet=False, foot_h=10.0,  # pés integrados às cabeceiras: altura abaixo das longarinas
    inner_ear=True, ear_t=6.0,   # orelha por dentro da longarina (1 M5 horizontal no rasgo de dentro), em cada canto
    profile_foot_clearance=0.2,  # folga nominal por lado da lingueta no rasgo
    pad_h=8.0,                # altura do pé impresso abaixo das longarinas
    foot_wall=0.0,            # parede do lado de fora da longarina (0 = sem: perfil aparente por fora)
    foot_block=10.0,          # pé: bloco sob o ombro (X), junto da longarina; o miolo fica foot_h acima do chão
    endstop=True,
    es_roller_x=40.5,         # micro chave: |x| do centro do rolete (bloco do LM8LUU vai de x = 36 a 64)
    es_stickout=5.5,            # micro chave: quanto o rolete livre sai da face da cabeceira (aciona ~1,8 mm depois)
    es_top_gap=2.2,           # micro chave: do topo da chave ao topo da cabeceira (cabeças dos M2 rebaixadas)
    registration=True,
    board_clamps=True, clamp_x=45.0,  # presilhas da placa na borda de trás, em ±x (fora do monitor)
    clamp_overlap=3.0, clamp_t=1.5,             # quanto a presilha cobre da placa / espessura sobre ela
    beam_mon=False,           # monitor de potência fixo (BPW34 sob o berço, na ponta da varredura); removido da montagem
    beam_mon_clear=3.0,       # fundo do bloco do monitor -> topo da mesa
    focus_ptr=False,          # removido da montagem; medidor de foco: 2 ponteiros 650 nm convergindo no foco, sob a LSU (esboço)
    focus_ptr_y=167.0,        # y do ponto de convergência: onde o fundo da carcaça já sobe o bastante (>= ~157 no bloco)
    focus_ptr_gap=1.5,        # bloco -> fundo da carcaça, mínimo
)


def _lsu_optica(d):
    from ponte import modulo                          # peças em build123d (cad/b123d/)
    return modulo("lsu_brother").optica(d)


def derivadas(P=P):
    """Cotas calculadas a partir de P (mm), num dict: base, curso, alturas, micro chave."""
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
    sy = tc_mid + P["laser_shift"]                    # linha de varredura: meio do curso, deslocada para trás
    tp = tc_mid - P["laser_shift"]                    # posição desenhada do carro: deslocada para frente

    # alturas: a mesa passa por cima do motor e das cabeceiras
    sz = P["motor_lift"] + 42.3 / 2                   # eixo do fuso = centro do NEMA17 (608 na cabeceira da frente)
    motor_top = sz + 42.3 / 2
    z_rod = math.ceil(motor_top + P["motor_table_clear"] - P["blk_above"])
    end_h = z_rod + 10.0
    z_tb = z_rod + P["blk_above"]                     # fundo da mesa
    z_board = z_tb + P["table_t"]
    z_focus = z_board + P["board_t"]
    lsu_d = dict(focus=P["lsu_focus"], fm_shift=P["lsu_fm_shift"])   # override do BR da LSU
    opt = _lsu_optica(lsu_d)
    z_exit = z_focus + opt["drop"]                    # origem da LSU (boca com o espelho final da Brother)
    sy_lsu = sy - opt["beam_y"]                       # y da origem da LSU: o feixe cai na linha sy
    ew = P["end_wing"]
    seat = 6.0                                        # plástico sob a arruela do M5 (rebaixo Ø11)
    # micro chave (cabeceira de trás), modelo STEP em cad/vendor: corpo 13 x 6,65 x 5,76, furos
    # Ø2,2 em x = ±3,5 / y = -1,9, terminais até y = -6,125, rolete (centro x = 7,9) livre em
    # y = 8,76. Fica deitada com a alavanca para -Y; geometria comum ao rebaixo e ao ressalto
    es_xc = P["es_roller_x"] - 7.9                   # |x| do centro da chave
    es_zs = end_h - P["es_top_gap"] - 5.76           # fundo da chave (cabeças dos M2 abaixo do topo)
    es_yb = fy - edb - P["es_stickout"] + 8.76       # Y = es_yb - y_STEP
    es_pilot = 6.0                                   # piloto Ø1,6 dos M2x10 (5,76 de chave + 4,2)
    return {k: v for k, v in locals().items() if k != "P"}
