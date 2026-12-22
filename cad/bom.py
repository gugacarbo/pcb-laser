"""Lista de materiais (BOM) do PCB Laser, extraída do modelo FreeCAD.

Cada peça do documento recebe propriedades no grupo "BOM" (BOM_Item,
BOM_Category, BOM_Spec, BOM_Qty, BOM_Length, BOM_Note) a partir das regras
por nome em RULES. Peças sem regra são listadas como "não classificadas".
Ferragens que não estão modeladas vêm da planilha "BOM_Extra".

Uso:
  - pelo gerador: gen_mvp.py chama bom.update(doc, ...) no fim do build();
  - no console do FreeCAD / MCP (documento "mvp" aberto ou cad/mvp.FCStd):
        __file__ = "<repo>/cad/bom.py"; exec(open(__file__).read())
  - sem interface:
        ~/Applications/FreeCAD_*.AppImage freecadcmd <repo>/cad/bom.py

Saídas: planilhas "BOM" (por uso) e "BOM_Total" (agregado de compra) no
documento, cad/gerados/bom_v2*.csv e docs/bom_v2.md.
A v1 tinha cópia própria em cad/versions/v1/bom.py (ver git, commit c4d5ff2).
"""
import csv
import math
import os
import re
import sys

import FreeCAD as App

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


ROOT = _pcb_raiz()
DOC_NAME = "mvp"
DOC_PATH = os.path.join(ROOT, "cad", "mvp.FCStd")
CSV_PATH = os.path.join(ROOT, "cad", "gerados", "bom_v2.csv")
TOTALS_CSV_PATH = os.path.join(ROOT, "cad", "gerados", "bom_v2_totais.csv")
MD_PATH = os.path.join(ROOT, "docs", "bom_v2.md")

STOCK_2020 = 1000.0   # barra comercial de perfil 2020 (mm) para o plano de corte
KERF = 3.0            # perda por corte da serra (mm)
SQ2 = math.sqrt(2)

# Estimativa de filamento das peças "Impresso 3D" a partir do sólido do CAD:
#   casca  = min(V, área × shell)        (perímetros + topo/fundo)
#   volume = casca + infill × (V − casca)
#   gramas = volume × densidade; metros = volume / seção do filamento
# Erro típico ±15% contra o fatiador. Para o valor exato, fatie o STL.
FILAMENT = dict(material="PETG", density=1.27, diameter=1.75,   # g/cm³, mm
                shell=1.2, infill=0.30, waste=0.10)             # mm, fração, perda (suporte/purga)
INFILL_OVERRIDE = [(r"^(Tower|Post)_", 0.40), (r"^LSU_(Bracket|Standoffs)_", 0.40), (r"^(Gusset|Brace)", 0.40), (r"^End_(Front|Back)_print$", 0.20)]

PROFILE = "Perfil 2020 B-type rasgo 6"
CAT_ORDER = ["Perfil 2020", "Movimento linear", "Transmissão", "Fixação",
             "Chapas / usinados", "Impresso 3D", "Outros"]


# ------------------------------------------------------------- medidas
def _dims(o):
    bb = o.Shape.optimalBoundingBox() if hasattr(o.Shape, "optimalBoundingBox") else o.Shape.BoundBox
    return sorted([bb.XLength, bb.YLength, bb.ZLength])


def _longest_line(o):
    """Maior aresta reta da peça. Num perfil é o comprimento; numa mão francesa
    em meia-esquadria é a aresta longa (o que sai da barra). Não depende do
    BoundBox, que fica folgado quando a forma vem de um arquivo salvo."""
    return max((e.Length for e in o.Shape.Edges if e.Curve.TypeId == "Part::GeomLine"),
               default=0.0)


def _len_max(o):
    return _longest_line(o) or _dims(o)[2]


def _brace_len(o):
    return _longest_line(o)


def _plate_spec(o):
    d = _dims(o)
    return f"{d[2]:.0f}x{d[1]:.0f}x{d[0]:.0f} mm"


def _n_solids(o):
    return max(1, len(o.Shape.Solids))


# ------------------------------------------------------------- regras
# (regex do nome, função -> dict | None). None = ignorar (não entra no BOM).
def _profile(role):
    def f(o):
        L = _len_max(o)
        return dict(item=f"{PROFILE} — {role}", cat="Perfil 2020",
                    spec=f"{L:.1f} mm", length=L, note="corte reto")
    return f


def _brace(role):
    def f(o):
        L = _brace_len(o)
        return dict(item=f"{PROFILE} — mão francesa {role}", cat="Perfil 2020",
                    spec=f"{L:.1f} mm (aresta longa)", length=L,
                    note=f"meia-esquadria 45° nas duas pontas, aresta curta {L - 40:.1f} mm")
    return f


def _fixed(item, cat, spec="", note="", qty=None):
    def f(o):
        return dict(item=item, cat=cat, spec=spec, note=note,
                    qty=_n_solids(o) if qty == "solids" else (qty or 1))
    return f


RULES = [
    (r"^Frame_Y_", _profile("longarina")),
    (r"^Frame_X_", _profile("travessa da base")),
    (r"^Portal_Top_X$", _profile("travessa do pórtico")),
    (r"^Upright_", _profile("coluna")),
    (r"^Brace_Base_", _brace("base (coluna→longarina)")),
    (r"^Brace_Top_", _brace("topo (coluna→travessa)")),

    (r"^Rod_8mm_", lambda o: dict(item="Varão retificado Ø8 h6", cat="Movimento linear",
                                  spec=f"{_len_max(o):.0f} mm", length=_len_max(o))),
    (r"^SK8_", _fixed("Suporte de varão SK8", "Movimento linear")),
    (r"^LM8UU_Block_.*_print$", _fixed("Bloco duplo dos LM8UU (1 por lado)", "Impresso 3D", note="PETG/ABS, 4× M3")),
    (r"^LM8UU_\w+$", _fixed("Rolamento linear LM8UU", "Movimento linear")),

    (r"^LeadScrew_Tr8_core$", lambda o: dict(
        item="Fuso trapezoidal Tr8 (passo conforme Params)", cat="Transmissão",
        spec=f"{_len_max(o):.0f} mm", length=_len_max(o),
        note="ponta Ø8 lisa no 608 e nos anéis (tornear) ou 608 direto na rosca; normalmente vendido com a porca")),
    (r"^LeadScrew_Tr8_thread$", None),
    (r"^Nut_T8$", _fixed("Porca T8 de flange (latão ou POM, sem mola)", "Transmissão", "flange Ø22, corpo Ø10,2 × 15",
                         note="a anti-backlash (~34 mm) não cabe no curso; exponha sempre no mesmo sentido "
                              "ou compense a folga no firmware")),
    (r"^Collar_8_", _fixed("Anel de trava Ø8 com parafuso (shaft collar)", "Transmissão", "Ø16 × 9",
                           note="fuso, um de cada lado do 608: segura o empuxo nos dois sentidos")),
    (r"^Blk_[LR]_Scr_M3x12_DIN912$", _fixed("Parafuso M3x12 DIN 912", "Fixação",
                                           note="aperto dos blocos LM8LUU sobre o rolamento (3 por bloco)", qty="solids")),
    (r"^Blk_[LR]_Washer_M3_DIN125$", _fixed("Arruela M3 DIN 125", "Fixação",
                                            note="aperto dos blocos LM8LUU: sob a cabeça, no rebaixo Ø7,6", qty="solids")),
    (r"^Blk_[LR]_Nut_M3_DIN934$", _fixed("Porca M3 DIN 934", "Fixação",
                                         note="aperto dos blocos LM8LUU: presa no alojamento sextavado da orelha", qty="solids")),
    (r"^Reg_Clamp_print$", _fixed("Presilha da placa (borda de trás)", "Impresso 3D",
                                  note="PETG; cobre 3 mm da placa", qty="solids")),
    (r"^Reg_Clamp_Scr_M3x6_DIN912$", _fixed("Parafuso M3x6 DIN 912", "Fixação",
                                            note="presilhas da placa -> mesa (macho M3)", qty="solids")),
    (r"^Coupler_5x8$", _fixed("Acoplador flexível 5x8", "Transmissão", "Ø19x25")),
    (r"^KP08_Housing$", _fixed("Mancal KP08", "Transmissão")),
    (r"^KP08_Bearing$", None),
    (r"^NEMA17_Y$", _fixed("Motor de passo NEMA17", "Transmissão", "corpo 40 mm",
                           "já disponível — sem custo")),
    (r"^NEMA17_Y_Shaft$", None),

    (r"^Bracket_2020_", _fixed("Cantoneira 2020 (zamac)", "Fixação")),
    (r"^Screws_ISO7380_M5x8", _fixed("Parafuso M5x8 ISO 7380", "Fixação",
                                     note="cantoneiras", qty="solids")),
    (r"^TNuts_M5_slot6", _fixed("Porca T M5 rasgo 6", "Fixação", note="cantoneiras", qty="solids")),
    (r"^Screws_DIN912_M5x16_brace", _fixed("Parafuso M5x16 DIN 912", "Fixação",
                                           note="mão francesa, passante", qty="solids")),
    (r"^TNuts_M5_brace", _fixed("Porca T M5 rasgo 6", "Fixação", note="mão francesa, passante",
                                qty="solids")),
    (r"^Screws_ISO7380_M5x10_gusset", _fixed("Parafuso M5x10 ISO 7380", "Fixação",
                                             note="mãos francesas impressas", qty="solids")),
    (r"^TNuts_M5_gusset", _fixed("Porca T M5 rasgo 6", "Fixação", note="mãos francesas impressas",
                                 qty="solids")),
    (r"^Screws_ISO7380_M5x8_shear", _fixed("Parafuso M5x8 ISO 7380", "Fixação",
                                            note="chapa de contraventamento -> colunas", qty="solids")),
    (r"^TNuts_M5_shear", _fixed("Porca T M5 rasgo 6", "Fixação", note="chapa de contraventamento -> colunas",
                                qty="solids")),
    (r"^Screws_DIN912_M5x30_column", _fixed("Parafuso M5x30 DIN 912", "Fixação",
                                            note="longarina -> núcleo da coluna (furo Ø5,5 + macho M5; usar arruela)",
                                            qty="solids")),
    (r"^FootPads$", lambda o: dict(item=f"Pé adesivo de borracha Ø12×{o.Shape.BoundBox.ZLength:g} (tipo Bumpon)",
                                   cat="Fixação", qty=len(o.Shape.Solids),
                                   note=("sob os pés das cabeceiras, 2 por canto" if len(o.Shape.Solids) > 4
                                         else "sob as longarinas, 1 por canto (a base fica 6 mm acima da bancada)"))),
    (r"^FootRubber_[LR]_(Front|Back)$", _fixed("Borracha adesiva para pé", "Fixação", "20 × 20 × 2 mm; furo Ø8 mm", note="uma sob cada pé impresso")),
    (r"^Foot_Profile_[LR]_(Front|Back)_print$", _fixed("Pé para perfil 2020", "Impresso 3D", note="pé deslizante, alojamento para porca M3")),
    (r"^FootFix_[LR]_(Front|Back)_Scr_M3x10_DIN912$", _fixed("Parafuso M3x10 DIN 912", "Fixação", note="trava por pressão nos pés dos perfis")),
    (r"^FootFix_[LR]_(Front|Back)_Washer_M3_DIN125$", _fixed("Arruela M3 DIN 125", "Fixação", note="pés dos perfis")),
    (r"^FootFix_[LR]_(Front|Back)_Nut_M3_DIN934$", _fixed("Porca M3 DIN 934", "Fixação", note="pés dos perfis")),
    (r"^Foot_", _fixed("Pé de borracha Ø20x10 com rosca M5", "Fixação", note="sob as longarinas, porca T no rasgo de baixo")),
    (r"^LSU_Carrier$", lambda o: dict(item="Berço da LSU (ajuste de foco)", cat="Chapas / usinados",
                                      spec=_plate_spec(o), note="alumínio 4 mm; 3 furos escareados M4 + furação da LSU")),
    (r"^Level_Screws_M4x35", _fixed("Parafuso M4x35 DIN 7991 (escareado)", "Fixação",
                                     note="nivelamento da LSU", qty="solids")),
    (r"^Level_Springs", _fixed("Mola de compressão Ø8 x 20 (mola de mesa de impressora 3D)", "Fixação",
                                note="nivelamento da LSU", qty="solids")),
    (r"^Level_Knobs_M4", _fixed("Porca serrilhada M4 (manípulo)", "Fixação",
                                 note="ajuste de foco por baixo da chapa", qty="solids")),
    (r"^Endstop_Y$", _fixed("Fim de curso óptico (chave de fenda TCST2103, placa endstop)", "Outros",
                            note="Y, na travessa da frente")),
    (r"^Endstop_Mount_print$", _fixed("Suporte do fim de curso", "Impresso 3D")),
    (r"^Endstop_Flag_print$", _fixed("Bandeira do fim de curso (sob a mesa)", "Impresso 3D")),
    (r"^Screw_ISO7380_M5x10_endstop", _fixed("Parafuso M5x10 ISO 7380", "Fixação", note="suporte do fim de curso",
                                             qty="solids")),
    (r"^TNut_M5_endstop", _fixed("Porca T M5 rasgo 6", "Fixação", note="suporte do fim de curso", qty="solids")),
    (r"^Reg_Pins", _fixed("Pino-guia Ø3 x 7,4 (dowel h6)", "Movimento linear",
                          note="registro dupla face, em X=0; furo Ø3 na placa", qty="solids")),
    (r"^Reg_Fence_print$", _fixed("Esquadro de registro da placa (canto frente-esquerda)", "Impresso 3D",
                                  note="1,4 mm de altura: abaixo da superfície da placa")),
    (r"^Portal_ShearPanel$", lambda o: dict(item="Chapa de contraventamento do pórtico", cat="Chapas / usinados",
                                            spec=_plate_spec(o), note="alumínio 3 mm, atrás das colunas; janela p/ cabos")),
    (r"^Screws_ISO7380_M5x10_plate", _fixed("Parafuso M5x10 ISO 7380", "Fixação",
                                            note="placas 45° das mãos francesas", qty="solids")),
    (r"^TNuts_M5_plate", _fixed("Porca T M5 rasgo 6", "Fixação", note="placas 45° das mãos francesas",
                                qty="solids")),

    (r"^Table$", lambda o: dict(item="Mesa", cat="Chapas / usinados", spec=_plate_spec(o),
                                note="alumínio ou MDF, 8 furos M3")),
    (r"^LSU_Plate$", lambda o: dict(item="Chapa de apoio da LSU", cat="Chapas / usinados",
                                    spec=_plate_spec(o), note="alumínio 6 mm (é a travessa do pórtico); janela do feixe")),
    (r"^NutBracket_print$", _fixed("Suporte da porca T8", "Impresso 3D", note="PETG, impresso em pé (face de trás na mesa, rebaixo do flange da porca para cima); 4 insertos M3 no topo")),
    (r"^Brace_Print_", _fixed("Mão francesa impressa (esquadro vazado 70 mm)", "Impresso 3D",
                              note="PETG, 4 paredes / 40% infill; substitui a cantoneira do canto")),
    (r"^BracePlate_\w+Top_print$", _fixed("Placa 45° da mão francesa — dupla, na coluna", "Impresso 3D",
                                         note="PETG 5 mm, face externa")),
    (r"^BracePlate_\w+[FB]_print$", _fixed("Placa 45° da mão francesa — na longarina", "Impresso 3D",
                                          note="PETG 5 mm, face externa")),
    (r"^Gusset_Top_\w+_print$", _fixed("Esquadro coluna -> chapa da LSU (lateral)", "Impresso 3D",
                                       note="PETG, 100% na região dos furos")),
    (r"^Gusset_Front_\w+_print$", _fixed("Esquadro coluna -> chapa da LSU (frontal)", "Impresso 3D",
                                         note="PETG, 100% na região dos furos")),
    (r"^KP08_Shelf_print$", lambda o: dict(item="Prateleira do KP08 (face da travessa da frente)", cat="Impresso 3D", spec=_plate_spec(o))),
    (r"^MotorPlate$", lambda o: dict(item="Placa do motor", cat="Impresso 3D", spec=_plate_spec(o))),
    (r"^KP08_Shim_print$", lambda o: dict(item="Calço do KP08", cat="Impresso 3D", spec=_plate_spec(o))),

    # só visual / referência
    # --- v2 (MVP) ---
    (r"^LM8LUU_Block_\w+_print$", _fixed("Bloco do LM8LUU", "Impresso 3D", note="PETG, impresso em pé (ponta da frente, com o batente, na mesa); 4 insertos M3 no topo + fenda de aperto com 3 M3x12, arruelas e porcas presas na orelha; LM8LUU entra por trás até o batente")),
    (r"^LM8LUU_[LR]$", _fixed("Rolamento linear LM8LUU (longo)", "Movimento linear", "Ø8×Ø15×45")),
    (r"^End_Front_print$", _fixed("Cabeceira da frente (varões + 608 + fim de curso)", "Impresso 3D",
                                  note="PETG, 20% gyroid; prende as longarinas")),
    (r"^End_Back_print$", _fixed("Cabeceira de trás (varões + motor)", "Impresso 3D",
                                 note="PETG, 20% gyroid; prende as longarinas")),
    (r"^Tower_[LR]_print$", _fixed("Torre do pórtico", "Impresso 3D", note="PETG, 4 perímetros, 40% gyroid")),
    (r"^Tower_BackPanel$", lambda o: dict(item="Chapa de contraventamento das torres", cat="Chapas / usinados",
                                          spec=_plate_spec(o), note="alumínio 2 mm (ou ACM 3 mm)")),
    (r"^LSU_Base$", lambda o: dict(item="Chapa da LSU", cat="Chapas / usinados", spec=_plate_spec(o),
                                   note="alumínio 3 mm; janela do feixe; foco por calços")),
    (r"^Bearing_608$", _fixed("Rolamento 608ZZ", "Transmissão", "8×22×7", note="mancal do fuso na cabeceira")),
    (r"^Endstop_Switch$", _fixed("Micro chave fim de curso com alavanca de rolete, 13 x 6,5 x 5,8 mm (furos M2, passo 7)", "Outros")),
    (r"^Fix_M5x12_DIN912_x\d+$", _fixed("Parafuso M5x12 DIN 912", "Fixação", note="cabeceiras e pilares -> longarinas",
                                         qty="solids")),
    (r"^Fix_Washer_M5_x\d+$", _fixed("Arruela M5 DIN 125", "Fixação", note="cabeceiras e pilares: sob os M5, no plástico",
                                       qty="solids")),
    (r"^Fix_TNut_M5_x\d+$", _fixed("Porca T M5 rasgo 6", "Fixação", note="cabeceiras e pilares -> longarinas",
                                    qty="solids")),
    (r"^Post_[LR][FB]_print$", _fixed("Pilar do berço da LSU", "Impresso 3D",
                                      note="PETG, 4 perímetros, 40% gyroid; 2× M5 no rasgo de fora da longarina, 2 insertos M5 no topo")),
    (r"^LSU_Standoffs_[LR]_print$", _fixed("Coluna da orelha da LSU (topo a 5°)", "Impresso 3D",
                                           note="PETG 40%; 3 alturas (frente/meio/trás), 2 de cada; inserto M3 em cima e embaixo",
                                           qty="solids")),
    (r"^LSU_Bracket_[LR]_print$", _fixed("Berço da ponta da LSU (topo inclinado 5°)", "Impresso 3D",
                                         note="PETG, 4 perímetros, 40% gyroid; 3 insertos M3 em cima e 3 embaixo")),
    (r"^LSU_Cradle$", lambda o: dict(item="Chapa do berço da LSU", cat="Chapas / usinados", spec=_plate_spec(o),
                                     note="alumínio 3 mm; rasgo do feixe (largura útil + 20) × 10; abaixo da LSU, acima da placa")),
    (r"^LSU_BaseOptica_print$", _fixed("Base óptica única da LSU (rotor + lentes + espelhos)", "Impresso 3D",
                                       note="PETG, 4 perímetros, 30% giroide; imprimir com o fundo na mesa, suporte só sob os blocos da lente 1, a viga de cima e o tirante; leva os assentos do motor e do laser; lentes presas por garras com mola, espelho final colado em 3 ressaltos")),
    (r"^LSU_MirrorMount_Carrier_print$", _fixed("Suporte ajustável do espelho do fundo", "Impresso 3D",
                                                note="PETG, 4 perímetros, 100%; imprimir deitado, espelho para cima; colar o espelho nos 3 ressaltos")),
    (r"^LSU_MirrorMount_Balls_6mm_", _fixed("Esfera de aço Ø6", "Fixação",
                                            note="espelho do fundo: 2 coladas no suporte (cone e V da base), 1 colada na base sob o ajuste", qty="solids")),
    (r"^LSU_MirrorMount_Insert_M3x4_", _fixed("Inserto roscado M3 x 4 (heat-set, furo Ø4,0)", "Fixação",
                                              note="espelho do fundo: 1 no suporte (ajuste), 2 na base (molas)", qty="solids")),
    (r"^LSU_MirrorMount_Adj_M3x12_DIN912$", _fixed("Parafuso M3x12 DIN 912", "Fixação", note="espelho do fundo: ajuste do ângulo", qty="solids")),
    (r"^LSU_MirrorMount_Nut_M3_DIN934$", _fixed("Porca M3 DIN 934", "Fixação", note="espelho do fundo: contraporca do ajuste", qty="solids")),
    (r"^LSU_MirrorMount_Scr_M3x20_DIN912$", _fixed("Parafuso M3x20 DIN 912", "Fixação", note="espelho do fundo: puxa o suporte pela mola", qty="solids")),
    (r"^LSU_MirrorMount_Washer_M3_DIN125$", _fixed("Arruela M3 DIN 125", "Fixação", note="espelho do fundo: sobre a mola", qty="solids")),
    (r"^LSU_MirrorMount_Spring_5x8$", _fixed("Mola de compressão Ø5 x 8 (fio 0,5)", "Fixação", note="espelho do fundo: pré-carga nas 3 esferas", qty="solids")),
    (r"^LSU_LensClamp_[12][LR]_print$", _fixed("Garra das lentes da LSU", "Impresso 3D",
                                               note="PETG, 4 perímetros, 100%; imprimir de cabeça para baixo; 2 da lente 1 e 2 da lente 2 (esquerda e direita são espelhadas)")),
    (r"^LSU_LensClamp_Insert_M3x4$", _fixed("Inserto roscado M3 x 4 (heat-set, furo Ø4,0)", "Fixação", note="garras das lentes: na base óptica", qty="solids")),
    (r"^LSU_LensClamp_Scr_M3x16_DIN912$", _fixed("Parafuso M3x16 DIN 912", "Fixação", note="garras das lentes: puxa a garra pela mola", qty="solids")),
    (r"^LSU_LensClamp_Washer_M3_DIN125$", _fixed("Arruela M3 DIN 125", "Fixação", note="garras das lentes: sobre a mola", qty="solids")),
    (r"^LSU_LensClamp_Spring_5x8$", _fixed("Mola de compressão Ø5 x 8 (fio 0,5)", "Fixação", note="garras das lentes: aperto", qty="solids")),
    (r"^LSU_LensShim_0p3$", _fixed("Calço da lente 2, 0,3 mm", "Fixação", note="lâmina de calibre, 3 x 5,6 mm; ter também 0,1/0,15/0,2/0,4/0,5 para nivelar as pontas", qty="solids")),
    (r"^LSU_Case_print$", _fixed("Caixa impressa compacta da LSU (bandeja)", "Impresso 3D",
                                 note="PETG/ABS, parede de 3 mm; substitui a carcaça da Brother; 6 insertos M3 das orelhas vão nos berços; recebe o miolo óptico doador"),
     ),
    (r"^LSU_Lid_print$", _fixed("Tampa plana impressa da caixa da LSU", "Impresso 3D",
                               note="PETG/ABS, 3 mm; 6× M3x8 nos insertos das bossas do rim")),
    (r"^LSU_Polygon$", _fixed("Unidade laser Brother LU7176001 (MFC-8890DW / HL-5340D) — doadora (miolo óptico)", "Outros",
                              note="1 feixe, polígono 6 faces, foco ~18 mm da janela; só o miolo é aproveitado, na caixa impressa compacta (150 mm úteis)")),
    # --- diodo 405 nm (parts/ld405.py) ---
    (r"^LSU_Laser405$", _fixed("Diodo laser 405 nm TO-18 Ø5,6 (substitui o de 780 nm)", "Outros",
                               note="já disponível; prensado no módulo Ø12; operar a ~80–100 mW; ESD: pinos em curto até soldar")),
    (r"^LSU_LD405_Module$", _fixed("Carcaça de módulo laser Ø12 x 30 p/ diodo 5,6 mm, com célula M9 x 0,5 e lente de vidro 405 nm", "Outros",
                                   note="comprar sem diodo; latão/cobre; a célula rosqueada é o ajuste de colimação")),
    (r"^LSU_LD405_(LensCell|Lens)$", None),        # vêm com a carcaça do módulo
    (r"^LSU_LD405_Slit$", _fixed("Fenda do diodo 405 (trocável)", "Chapas / usinados",
                                 note="chapa 0,5 mm (latão/alumínio/lâmina), 15 × 12 mm; fenda 1 × 5 mm; encaixa no rasgo do carro; fazer várias larguras")),
    (r"^LSU_RotorMount_Plate_print$", _fixed("Placa do motor do polígono", "Impresso 3D",
        note="PETG ou ASA, 4 perímetros, 60%; imprimir plana, ressaltos para cima; furação do motor ESTIMADA (conferir na peça); calços M3 sob os 4 assentos")),
    (r"^LSU_RotorMount_Insert_M3x4$", _fixed("Inserto roscado M3 x 4 (heat-set, furo Ø4,0)", "Fixação",
        note="motor do polígono: 4 na base, 4 na placa", qty="solids")),
    (r"^LSU_RotorMount_Scr_M3x16_DIN912$", _fixed("Parafuso M3x16 DIN 912", "Fixação",
        note="placa do motor -> base óptica", qty="solids")),
    (r"^LSU_RotorMount_Scr_M3x6_DIN912$", _fixed("Parafuso M3x6 DIN 912", "Fixação",
        note="motor do polígono -> placa", qty="solids")),
    (r"^LSU_RotorMount_Washer_M3_DIN125$", _fixed("Arruela M3 DIN 125", "Fixação",
        note="motor do polígono e placa", qty="solids")),
    (r"^LSU_LaserMount_Carriage_print$", _fixed("Carro do laser 405 (V ajustável)", "Impresso 3D",
        note="ASA ou PETG, 4 perímetros, 60%; imprimir como montado, sem suporte")),
    (r"^LSU_LaserMount_Strap$", _fixed("Chapa do laser 405, 3 mm, em T", "Chapas / usinados",
        note="alumínio; 20,7 × 27 mm, 2 furos Ø3,4; prende o módulo e dissipa (pasta térmica)")),
    (r"^LSU_LaserMount_Insert_M3x4$", _fixed("Inserto roscado M3 x 4 (heat-set, furo Ø4,0)", "Fixação",
        note="laser: 3 na base (mira), 2 no carro (chapa)", qty="solids")),
    (r"^LSU_LaserMount_Scr_M3x16_DIN912$", _fixed("Parafuso M3x16 DIN 912", "Fixação",
        note="laser: 3 de mira, 2 da chapa", qty="solids")),
    (r"^LSU_LaserMount_Washer_M3_DIN125$", _fixed("Arruela M3 DIN 125", "Fixação",
        note="laser: mira e chapa", qty="solids")),
    (r"^LSU_LaserMount_Spring_5x8$", _fixed("Mola de compressão Ø5 x 8 (fio 0,5)", "Fixação",
        note="laser: sob o carro, nos 3 parafusos de mira", qty="solids")),
    (r"^LSU_LD405E_DriverPCB$", lambda o: dict(item="Placa do driver do laser 405 (projeto próprio)", cat="Outros",
                                               spec=f"{o.Shape.BoundBox.XLength:.1f} × {o.Shape.BoundBox.YLength:.0f} × 1,6",
                                               note="corrente constante + modulação rápida; 4 furos Ø2,4; esquemático a definir (seção 5)")),
    (r"^LSU_LD405E_DriverParts$", _fixed("Componentes do driver 405 (MOSFET DPAK, amp. op. SOIC-8, shunt 2512, eletrolítico, trimpot 3296W)", "Outros",
                                         note="indicativos: definir no esquemático")),
    (r"^LSU_LD405E_J1_PH2$", _fixed("Conector JST-PH 2 vias vertical (base + plugue)", "Outros", note="diodo -> driver")),
    (r"^LSU_LD405E_J2_XH4$", _fixed("Conector JST-XH 4 vias entrada lateral (S4B-XH-A + plugue)", "Outros",
                                    note="entrada do driver")),
    (r"^LSU_LD405E_(Wire_\w+|Cable)$", None),       # fio e cabo: na BOM_Extra (por comprimento)
    (r"^BeamMon_Block_print$", _fixed("Bloco do monitor de potência fixo (BPW34 + TIA)", "Impresso 3D",
                                      note="sob a chapa do berço, ponta +X da varredura; PETG preto")),
    (r"^BeamMon_BPW34$", _fixed("Fotodiodo BPW34 (DIP, Vishay)", "Outros", note="monitor de potência fixo")),
    (r"^BeamMon_Active$", None),                      # área sensível: parte do BPW34
    (r"^BeamMon_Diffuser$", _fixed("Difusor de PTFE 6 × 6 × 1 mm", "Outros",
                                   note="monitor fixo; alternativa: 2–4 folhas de papel sulfite")),
    (r"^BeamMon_TIA_PCB$", _fixed("Placa perfurada 17 × 17 mm (TIA do monitor)", "Outros",
                                  note="cortar de uma placa padrão 2,54 mm")),
    (r"^BeamMon_TIA_Opamp$", _fixed("Amp. op. MCP6022 (DIP-8, 10 MHz, rail-to-rail)", "Outros",
                                    note="monitor fixo: transimpedância + filtro/buffer")),
    (r"^BeamMon_Cable$", None),                       # cabo: na BOM_Extra
    (r"^FocusPtr_Block_print$", _fixed("Suporte do medidor de foco (2 ponteiros 650 nm)", "Impresso 3D",
                                       note="PETG; janela da chapa do berço, sob a LSU (y = 167); 2 insertos M3")),
    (r"^FocusPtr_Rocker_print$", _fixed("Balancim do medidor de foco", "Impresso 3D",
                                        note="PETG; leva o módulo da direita; gira no pino M3x18")),
    (r"^FocusPtr_Laser650$", _fixed("Módulo laser 650 nm 5 mW Ø6 x 10,5 mm, ponto (3–5 V)", "Elétrica",
                                    note="medidor de foco: o da esquerda colado no bloco, o da direita no balancim",
                                    qty="solids")),
    (r"^FocusPtr_(Lens|Wires|Cable)$", None),         # lente e fios: parte do módulo; cabo: na BOM_Extra
    (r"^FocusPtr_Pivot_M3x18_DIN912$", _fixed("Parafuso M3x18 DIN 912", "Fixação",
                                              note="medidor de foco: pino do balancim (rosca no inserto)", qty="solids")),
    (r"^FocusPtr_Adj_M3x12_DIN912$", _fixed("Parafuso M3x12 DIN 912", "Fixação",
                                            note="medidor de foco: ajuste da altura (chave Allen 2,5 longa, pelo lado direito)",
                                            qty="solids")),
    (r"^FocusPtr_Insert_M3$", _fixed("Inserto roscado M3 x 5,7 (heat-set, furo Ø4,0)", "Fixação",
                                     note="medidor de foco: pino do balancim e parafuso de ajuste", qty="solids")),
    (r"^FocusPtr_Spring_5x8$", _fixed("Mola de compressão Ø5 x 8 (fio 0,5)", "Fixação",
                                      note="medidor de foco: empurra o braço do balancim contra o ajuste", qty="solids")),
    (r"^FocusPtr_Scr_M3x6_DIN912$", _fixed("Parafuso M3x6 DIN 912", "Fixação",
                                           note="medidor de foco: suporte -> chapa do berço (rosca M3 na chapa)", qty="solids")),
    (r"^Motor_Scr_M3x(\d+)_DIN912$", lambda o: dict(
        item="Parafuso M3x" + o.Name.split("_M3x")[1].split("_")[0] + " DIN 912", cat="Fixação",
        note="NEMA17 -> cabeceira de trás (por dentro, no rebaixo)", qty=_n_solids(o))),
    (r"^Motor_Washer_M3_DIN125$", _fixed("Arruela M3 DIN 125", "Fixação",
                                         note="NEMA17: sob os M3 no rebaixo da cabeceira", qty="solids")),
    (r"^Tbl_Scr_M3x8_DIN7991$", _fixed("Parafuso M3x8 DIN 7991 (escareado)", "Fixação",
                                       note="mesa -> blocos LM8LUU (8) e suporte da porca T8 (4), nos insertos; "
                                            "cabeça rente à mesa", qty="solids")),
    (r"^BeamMon_Scr_M3x8_DIN912$", _fixed("Parafuso M3x8 DIN 912", "Fixação",
                                          note="monitor fixo: bloco -> chapa do berço (rosca M3 na chapa)", qty="solids")),
    (r"^BeamMon_Scr_M2x6_DIN912$", _fixed("Parafuso M2x6 DIN 912", "Fixação",
                                          note="monitor fixo: placa do TIA -> bloco (rosqueia no plástico, furo Ø1,7)",
                                          qty="solids")),
    (r"^LSU_LD405F_Scr_M2x4_DIN912$", _fixed("Parafuso M2x4 DIN 912", "Fixação",
                                              note="diodo 405: fenda -> sela", qty="solids")),
    (r"^LSU_LD405F_Grub_M3x4_nylon$", _fixed("Parafuso sem cabeça M3x4 com ponta de nylon", "Fixação",
                                             note="diodo 405: trava o módulo na sela (deixa girar)", qty="solids")),
    (r"^LSU_LD405F_Scr_M3x8_DIN7984$", _fixed("Parafuso M3x8 DIN 7984 (cabeça baixa)", "Fixação",
                                              note="diodo 405: carro -> sela, por baixo", qty="solids")),
    (r"^LSU_LD405F_Washer_M3_car$", _fixed("Arruela M3 DIN 125", "Fixação",
                                           note="diodo 405: carro (sob os M3 de cabeça baixa)", qty="solids")),
    (r"^LSU_LD405F_Scr_M3x\d+_DIN912_adj$", _fixed("Parafuso M3 DIN 912 (mira do LD405 dobrado)", "Fixação",
                                                   note="carro -> pedestal em cunha (piloto Ø3,2 no plástico); oeste rebaixado no carro", qty="solids")),
    (r"^LSU_LD405F_Scr_M3x16_DIN912$", _fixed("Parafuso M3x16 DIN 912", "Fixação",
                                              note="diodo 405: 3 pontos de mira (carro -> pedestal)", qty="solids")),
    (r"^LSU_LD405F_Washer_M3_adj$", _fixed("Arruela M3 DIN 125", "Fixação", note="diodo 405: pontos de mira", qty="solids")),
    (r"^LSU_LD405F_Spring_5x8$", _fixed("Mola de compressão Ø5 x 8 (fio 0,5)", "Fixação",
                                        note="diodo 405: entre o carro e o pedestal (bolso de 3 mm)", qty="solids")),
    (r"^LSU_LD405F_Insert_M3$", _fixed("Inserto roscado M3 x 5,7 (heat-set, furo Ø4,0)", "Fixação",
                                       note="diodo 405: pedestal", qty="solids")),
    (r"^LSU_LD405F_Scr_M3x(\d+)_DIN912_floor$", lambda o: dict(
        item="Parafuso M3x" + o.Name.split("_M3x")[1].split("_")[0] + " DIN 912", cat="Fixação",
        note="diodo 405: pedestal -> piso da LSU (furar Ø3,4)", qty=_n_solids(o))),
    (r"^LSU_LD405F_Washer_M3_floor$", _fixed("Arruela M3 DIN 125", "Fixação",
                                             note="diodo 405: piso (em cima e embaixo)", qty="solids")),
    (r"^LSU_LD405F_Nut_M3_DIN439$", _fixed("Porca M3 fina DIN 439", "Fixação",
                                           note="diodo 405: sob o piso da LSU (pouca folga até a chapa do berço)", qty="solids")),
    (r"^LSU_LD405F_Scr_M2x6_DIN912$", _fixed("Parafuso M2x6 DIN 912", "Fixação",
                                             note="diodo 405: placa do driver -> bossas (rosqueia no plástico, furo Ø1,7)",
                                             qty="solids")),
    (r"^LSU_LD405F_Shrink_1_5$", _fixed("Termo-retrátil Ø1,5 (2:1)", "Outros", note="diodo 405: emendas dos pinos, ~6 mm cada",
                                        qty="solids")),
    (r"^LSU_LD405F_Grommet_6$", _fixed("Passa-fio de borracha p/ furo Ø6", "Fixação",
                                       note="diodo 405: cabo do driver na parede +X da LSU (furar Ø6)", qty="solids")),
    (r"^LSU_\w+$", None),
    (r"^(PCB_Board|Beam_\w+|Scan_Line)$", None),
]

PROPS = [("BOM_Item", "App::PropertyString"), ("BOM_Category", "App::PropertyString"),
         ("BOM_Spec", "App::PropertyString"), ("BOM_Note", "App::PropertyString"),
         ("BOM_Qty", "App::PropertyInteger"), ("BOM_Length", "App::PropertyFloat"),
         ("BOM_Skip", "App::PropertyBool"), ("BOM_Grams", "App::PropertyFloat"),
         ("BOM_Meters", "App::PropertyFloat")]


def filament(o, fil=FILAMENT):
    """(gramas, metros) estimados para imprimir o objeto inteiro (todas as peças do compound)."""
    infill = next((f for pat, f in INFILL_OVERRIDE if re.match(pat, o.Name)), fil["infill"])
    V, A = o.Shape.Volume, o.Shape.Area
    shell = min(V, A * fil["shell"])
    vol = shell + infill * max(0.0, V - shell)                     # mm³
    return vol * fil["density"] / 1000.0, vol / (math.pi * fil["diameter"] ** 2 / 4) / 1000.0


def _rule_for(name):
    for pat, fn in RULES:
        if re.match(pat, name):
            return True, fn
    return False, None


def tag(doc):
    """Grava as propriedades BOM_* em cada Part::Feature. Retorna nomes sem regra."""
    unknown = []
    for o in doc.Objects:
        if o.TypeId != "Part::Feature":
            continue
        found, fn = _rule_for(o.Name)
        if not found:
            unknown.append(o.Name)
            continue
        for p, t in PROPS:
            if p not in o.PropertiesList:
                o.addProperty(t, p, "BOM")
        if fn is None:
            o.BOM_Skip = True
            continue
        d = fn(o)
        o.BOM_Skip = False
        o.BOM_Item = d["item"]
        o.BOM_Category = d["cat"]
        o.BOM_Spec = d.get("spec", "")
        o.BOM_Note = d.get("note", "")
        o.BOM_Qty = int(d.get("qty", 1))
        o.BOM_Length = float(d.get("length", 0.0))
        o.BOM_Grams, o.BOM_Meters = filament(o) if o.BOM_Category == "Impresso 3D" else (0.0, 0.0)
    return unknown


# ------------------------------------------------------------- extras
def extras(doc):
    """Linhas da planilha BOM_Extra: A=item B=categoria C=medida D=qtd E=obs."""
    rows = []
    sh = doc.getObject("BOM_Extra")
    if sh is None:
        return rows
    r = 2
    while True:
        try:
            it = sh.get(f"A{r}")
        except Exception:
            break
        if not it:
            break

        def g(c):
            try:
                return str(sh.get(f"{c}{r}"))
            except Exception:
                return ""
        rows.append(dict(item=str(it), cat=g("B") or "Outros", spec=g("C"),
                         qty=int(float(g("D") or 1)), note=g("E"), length=0.0,
                         objs=["(não modelado)"], g=0.0, m=0.0))
        r += 1
    return rows


def write_extras(doc, rows):
    """Cria/atualiza a planilha BOM_Extra. rows: (item, categoria, medida, qtd, obs)."""
    sh = doc.getObject("BOM_Extra") or doc.addObject("Spreadsheet::Sheet", "BOM_Extra")
    sh.clearAll()
    for c, h in zip("ABCDE", ("Item", "Categoria", "Medida", "Qtd", "Obs")):
        sh.set(f"{c}1", h)
    for r, (it, cat, spec, q, note) in enumerate(rows, start=2):
        sh.set(f"A{r}", "'" + it)
        sh.set(f"B{r}", "'" + cat)
        sh.set(f"C{r}", "'" + spec if spec else "")
        sh.set(f"D{r}", str(q))
        sh.set(f"E{r}", "'" + note if note else "")
    return sh


# ------------------------------------------------------------- coleta
def collect(doc):
    """Agrupa por (item, medida). Retorna (linhas, cortes_2020, não_classificados)."""
    unknown = tag(doc)
    agg, cuts = {}, []
    for o in doc.Objects:
        if o.TypeId != "Part::Feature" or "BOM_Item" not in o.PropertiesList or o.BOM_Skip:
            continue
        key = (o.BOM_Item, o.BOM_Spec, o.BOM_Note)
        row = agg.setdefault(key, dict(item=o.BOM_Item, cat=o.BOM_Category, spec=o.BOM_Spec,
                                       note=o.BOM_Note, qty=0, length=o.BOM_Length, objs=[],
                                       g=0.0, m=0.0))
        row["qty"] += o.BOM_Qty
        row["g"] += o.BOM_Grams
        row["m"] += o.BOM_Meters
        row["objs"].append(o.Name)
        if o.BOM_Category == "Perfil 2020":
            cuts.append((o.BOM_Length, o.Name))
    rows = list(agg.values()) + extras(doc)
    rows.sort(key=lambda r: (CAT_ORDER.index(r["cat"]) if r["cat"] in CAT_ORDER else 99,
                             r["item"], -r.get("length", 0)))
    return rows, sorted(cuts, reverse=True), unknown


def cut_plan(cuts, stock=STOCK_2020, kerf=KERF):
    """First-fit decreasing: distribui os cortes em barras de `stock` mm."""
    bars = []
    for L, name in sorted(cuts, reverse=True):
        if L > stock:
            raise ValueError(f"{name}: {L} mm maior que a barra de {stock} mm")
        for b in bars:
            if b["free"] >= L + kerf:
                b["cuts"].append((L, name))
                b["free"] -= L + kerf
                break
        else:
            bars.append(dict(cuts=[(L, name)], free=stock - L - kerf))
    return bars


def totals(rows):
    """Agregado de compra: soma por peça (nome antes de " — "), ignorando uso/obs.
    Peças com comprimento (perfil, varão, fuso) somam em mm; o resto em unidades."""
    agg = {}
    for r in rows:
        key = r["item"].split(" — ")[0]
        t = agg.setdefault(key, dict(item=key, cat=r["cat"], qty=0, mm=0.0, g=0.0, m=0.0, uses=[]))
        t["qty"] += r["qty"]
        t["g"] += r.get("g", 0.0)
        t["m"] += r.get("m", 0.0)
        t["mm"] += r.get("length", 0.0) * r["qty"]
        use = r["item"].split(" — ")[1] if " — " in r["item"] else r["note"]
        if use and use not in t["uses"]:
            t["uses"].append(use)
    out = list(agg.values())
    for t in out:
        t["total"] = f"{t['mm']:.1f} mm ({t['qty']} pç)" if t["mm"] > 0 else f"{t['qty']} un"
    out.sort(key=lambda t: (CAT_ORDER.index(t["cat"]) if t["cat"] in CAT_ORDER else 99, t["item"]))
    return out


# ------------------------------------------------------------- saídas
def write_totals_sheet(doc, tots):
    sh = doc.getObject("BOM_Total") or doc.addObject("Spreadsheet::Sheet", "BOM_Total")
    sh.clearAll()
    for c, h in zip("ABCDEFG", ("Categoria", "Item", "Total", "Qtd (un/pç)", "mm", "Usos", "Filamento (g)")):
        sh.set(f"{c}1", h)
    for r, t in enumerate(tots, start=2):
        sh.set(f"G{r}", str(round(t["g"], 1)) if t["g"] else "")
        sh.set(f"A{r}", "'" + t["cat"])
        sh.set(f"B{r}", "'" + t["item"])
        sh.set(f"C{r}", "'" + t["total"])
        sh.set(f"D{r}", str(t["qty"]))
        sh.set(f"E{r}", str(round(t["mm"], 1)) if t["mm"] else "")
        sh.set(f"F{r}", "'" + "; ".join(t["uses"]) if t["uses"] else "")
    return sh


def write_totals_csv(tots, path=TOTALS_CSV_PATH):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["categoria", "item", "qtd", "mm", "usos", "filamento_g", "filamento_m"])
        for t in tots:
            w.writerow([t["cat"], t["item"], t["qty"], round(t["mm"], 1) if t["mm"] else "",
                        "; ".join(t["uses"]), round(t["g"], 1) if t["g"] else "",
                        round(t["m"], 2) if t["m"] else ""])


def write_sheet(doc, rows):
    sh = doc.getObject("BOM") or doc.addObject("Spreadsheet::Sheet", "BOM")
    sh.clearAll()
    for c, h in zip("ABCDEFGH", ("Categoria", "Item", "Medida", "Qtd", "Obs", "Objetos",
                                 "Filamento (g)", "Filamento (m)")):
        sh.set(f"{c}1", h)
    for r, row in enumerate(rows, start=2):
        if row.get("g"):
            sh.set(f"G{r}", str(round(row["g"], 1)))
            sh.set(f"H{r}", str(round(row["m"], 2)))
        sh.set(f"A{r}", "'" + row["cat"])
        sh.set(f"B{r}", "'" + row["item"])
        sh.set(f"C{r}", "'" + row["spec"] if row["spec"] else "")
        sh.set(f"D{r}", str(row["qty"]))
        sh.set(f"E{r}", "'" + row["note"] if row["note"] else "")
        sh.set(f"F{r}", "'" + ", ".join(row["objs"]))
    return sh


def write_csv(rows, path=CSV_PATH):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["categoria", "item", "medida", "qtd", "obs", "objetos", "filamento_g", "filamento_m"])
        for r in rows:
            w.writerow([r["cat"], r["item"], r["spec"], r["qty"], r["note"], " ".join(r["objs"]),
                        round(r["g"], 1) if r.get("g") else "", round(r["m"], 2) if r.get("m") else ""])


def write_md(rows, tots, cuts, bars, path=MD_PATH, stock=STOCK_2020, kerf=KERF,
             title="v2 MVP", source="cad/mvp.FCStd"):
    total = sum(L for L, _ in cuts)
    lines = [f"# Lista de materiais — PCB Laser ({title})", "",
             f"> Gerado por `cad/bom.py` a partir de `{source}`. Não edite à mão:",
             "> rode o gerador (ou o próprio `bom.py`) de novo.", "",
             "## Totais de compra", "",
             "Soma de cada peça em todos os usos (perfil e varão em mm, sem perda de corte).", "",
             "| Categoria | Item | Total | Usos |", "|---|---|---:|---|"]
    for t in tots:
        lines.append(f"| {t['cat']} | {t['item']} | **{t['total']}** | {'; '.join(t['uses'])} |")
    pr = [r for r in rows if r.get("g")]
    if pr:
        fil = FILAMENT
        gt, mt = sum(r["g"] for r in pr), sum(r["m"] for r in pr)
        lines += ["", "## Filamento das peças impressas (estimativa)", "",
                  f"{fil['material']} {fil['diameter']} mm, {fil['density']} g/cm³; casca {fil['shell']} mm "
                  f"(perímetros + topo/fundo), preenchimento {fil['infill'] * 100:.0f}% "
                  "(40% em torres e esquadros, 20% nas cabeceiras). Calculado do sólido do CAD: erro típico ±15%; "
                  "o valor exato sai do fatiador.", "",
                  "| Peça | Qtd | g (total) | m (total) |", "|---|---:|---:|---:|"]
        for r in sorted(pr, key=lambda r: -r["g"]):
            lines.append(f"| {r['item']} | {r['qty']} | {r['g']:.0f} | {r['m']:.1f} |")
        lines += [f"| **Total** | | **{gt:.0f}** | **{mt:.1f}** |",
                  f"| Com {fil['waste'] * 100:.0f}% de perda (suporte, purga, teste) | | "
                  f"**{gt * (1 + fil['waste']):.0f}** | **{mt * (1 + fil['waste']):.1f}** |"]
    lines += ["", "# Detalhe por uso"]
    cat = None
    for r in rows:
        if r["cat"] != cat:
            cat = r["cat"]
            lines += ["", f"## {cat}", "", "| Item | Medida | Qtd | Obs |", "|---|---|---:|---|"]
        lines.append(f"| {r['item']} | {r['spec']} | {r['qty']} | {r['note']} |")
    lines += ["", "## Perfil 2020 — resumo", "",
              f"- **Total: {total:.1f} mm** ({len(cuts)} peças) — sem contar perda de corte.",
              f"- Com perda de {kerf:.0f} mm por corte: {total + kerf * len(cuts):.1f} mm.",
              "- Mãos francesas medidas na aresta longa (comprimento que sai da barra).", "",
              f"### Plano de corte (barras de {stock:.0f} mm, serra {kerf:.0f} mm)", "",
              "| Barra | Cortes (mm) | Sobra (mm) |", "|---:|---|---:|"]
    for i, b in enumerate(bars, 1):
        cs = " + ".join(f"{L:.1f}" for L, _ in b["cuts"])
        lines.append(f"| {i} | {cs} | {b['free']:.0f} |")
    lines += ["", f"{len(bars)} barra(s) de {stock:.0f} mm. Se comprar cortado na medida, "
              "peça as retas na medida e as mãos francesas no comprimento da aresta longa.", ""]
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    return total


def update(doc, stock=STOCK_2020, kerf=KERF, verbose=True, csv_path=CSV_PATH,
           totals_path=TOTALS_CSV_PATH, md_path=MD_PATH, title="v2 MVP", source="cad/mvp.FCStd"):
    rows, cuts, unknown = collect(doc)
    bars = cut_plan(cuts, stock, kerf)
    tots = totals(rows)
    write_sheet(doc, rows)
    write_totals_sheet(doc, tots)
    write_csv(rows, csv_path)
    write_totals_csv(tots, totals_path)
    total = write_md(rows, tots, cuts, bars, path=md_path, stock=stock, kerf=kerf,
                     title=title, source=source)
    if verbose:
        print(f"BOM: {len(rows)} linhas, {len(tots)} itens de compra | perfil 2020 = {total:.1f} mm em {len(cuts)} peças"
              f" -> {len(bars)} barra(s) de {stock:.0f} mm | filamento ≈ {sum(r.get('g', 0) for r in rows):.0f} g")
        if unknown:
            print("  sem regra de BOM:", ", ".join(unknown))
    return rows, tots, cuts, bars


def _main():
    try:
        doc = App.getDocument(DOC_NAME)
        opened = False
    except Exception:
        doc = App.openDocument(DOC_PATH)
        opened = True
    update(doc)
    doc.recompute()
    doc.save()
    if opened and not App.GuiUp:
        App.closeDocument(doc.Name)


# exec() no console/MCP -> __name__ != "bom"; freecadcmd bom.py -> "bom" mas com bom.py no argv;
# import pelo gerador -> "bom" sem argv: não roda.
if __name__ != "bom" or any(a.endswith("bom.py") for a in sys.argv):
    _main()
