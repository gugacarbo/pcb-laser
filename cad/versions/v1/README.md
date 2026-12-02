# Versão 1 — estrutura 2020 compacta (congelada em 2026-12-02)

Snapshot do protótipo v1: base em H de 2020 (230 × 278), mesa Y em varões Ø8 + LM8UU
(blocos duplos), fuso Tr8 com motor atrás, pórtico de 2 colunas com chapa da LSU como
travessa, mãos francesas impressas, chapa de contraventamento, ajuste de foco em 3 pontos,
fim de curso óptico, registro da placa e LSU típica A4 (medidas estimadas).

- `main_v1.FCStd` — modelo pronto (abre direto no FreeCAD).
- `gen_prototype.py`, `bom.py`, `parts/` — código que gerou o modelo.
- `docs/design.md`, `docs/bom.md`, `bom.csv`, `bom_totais.csv` — documentação e BOM da v1.

Atenção: o `gen_prototype.py` desta pasta ainda aponta para `cad/` (`_CAD_DIR`, `DOC_PATH`).
Para regenerar a v1, troque esses dois caminhos para esta pasta antes de rodar; senão ele
usa as peças atuais e sobrescreve `cad/main.FCStd`.
