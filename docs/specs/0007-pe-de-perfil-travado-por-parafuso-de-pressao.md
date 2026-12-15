---
status: accepted
date: 2026-12-07
builds-on: []
implemented-by: []
---

# Pé de perfil travado por parafuso de pressão

## Goal

Permitir fixar cada pé na posição desejada apertando o parafuso M3 contra o fundo metálico do rasgo do perfil, com reação na porca alojada no próprio pé.

## Flow

1. Inserir a porca e o pé no rasgo e posicioná-lo ao longo da longarina.
2. Apertar o parafuso pela sola até sua ponta encostar no fundo do rasgo; o esforço na porca puxa o pé e suas abas contra o perfil.
3. Afrouxar o parafuso para permitir deslocar o pé novamente.

## Contract

- Usar parafuso Allen M3×10, arruela e porca M3 existentes, com acesso pela sola, mantendo a altura nominal de apoio de 8 mm.
- Aprofundar o rebaixo inferior de 3,7 para 4,7 mm. Esta mudança substitui a profundidade da SPEC-0005; atualizar aquela especificação na mesma implementação.
- No modelo apertado, posicionar a ponta do parafuso em contato com o fundo do rasgo e sua cabeça dentro da sola. A arruela acompanha a cabeça; nesta posição ela não deve encostar no fundo do rebaixo, permitindo o curso de aperto.
- A porca sextavada deve continuar posicionada no alojamento e impedir rotação; a especificação SPEC-0006 deixa de excluir a fixação longitudinal nesta revisão.
- O modelo geométrico verifica espaço, curso e contato; a força de travamento e resistência do material exigem ensaio físico e não são garantidas pelo CAD.

## Edge cases

| # | WHEN ⟨trigger⟩ | THE SYSTEM SHALL ⟨response⟩ |
|---|---|---|
| 1 | WHEN o parafuso é representado apertado | THE SYSTEM SHALL posicionar sua ponta em contato com o perfil sem interseção volumétrica e manter a cabeça dentro da sola |
| 2 | WHEN o parafuso é afrouxado | THE SYSTEM SHALL manter folga entre sua ponta e o perfil para permitir deslizar o pé |
| 3 | WHEN a porca é inserida | THE SYSTEM SHALL manter o encaixe antirotação, o furo e a ausência de colisão com o pé e o perfil |
| 4 | WHEN o pé é gerado | THE SYSTEM SHALL gerar um sólido válido e manter a verificação de paredes e colisões |

## Out of scope

- Medir torque, carga, atrito, vibração, durabilidade ou resistência; depende de protótipo e ensaio.
- Acrescentar uma proteção entre parafuso e alumínio, dependente de necessidade identificada no ensaio.

## Open questions

Nenhuma para a geometria proposta. O proprietário deve avaliar a possibilidade de a ponta do parafuso marcar o perfil no ensaio físico.

## Definition of Done

Implementar verificações para os casos 1–3 em `cad/tests/pe_perfil.py` e preservar as checagens existentes:

```bash
make peca P=pe_perfil        # 0 inválida(s) — caso 4
make check                   # RESULTADO: OK; testes de contato, afrouxamento e porca — casos 1–3
make check-tudo              # RESULTADO: OK, incluindo paredes — caso 4
python3 scripts/docs-check   # saída 0
```

## Human review

- Conferir o funcionamento, a força necessária e eventuais marcas no perfil, com um pé impresso e os fixadores reais.

## Verification

```text
(fill in on close)
```
