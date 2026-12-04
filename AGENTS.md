# AGENTS.md — PCB Laser

```yaml
casa-repo-id: pcb-laser
casa-tier: T1
casa-version: 1.13
casa-standard-ref: 96f8d30197ebb7a5ddf11cd47ad14256b1a55767
```

Consulte o [CASA Standard 1.13](https://github.com/atplus-digital/casa-standard/blob/96f8d30197ebb7a5ddf11cd47ad14256b1a55767/STANDARD.md). Mantenha este guia curto e leia os capítulos do mapa conforme a tarefa; não os importe com `@import`.

## Contexto

O PCB Laser projeta uma máquina de bancada para expor fotorresiste de placas de circuito impresso, com varredura por uma unidade óptica de impressora e uma mesa linear. O CAD paramétrico é Python para FreeCAD 1.1. Escreva a documentação em português.

## Como rodar localmente

Da raiz, com GNU Make e `freecadcmd` disponíveis:

```bash
make help
make modelo             # gera build/mvp.FCStd sem atualizar os artefatos oficiais
```

Para configurar o FreeCAD ou regenerar as saídas oficiais com cores, leia o capítulo de validação abaixo.

## Como validar (DoD global do repo)

```bash
python3 scripts/docs-check   # saída 0; sem erros documentais
make check                   # saída 0 e RESULTADO: OK no ambiente FreeCAD
```

Antes de qualquer commit, confirme `RESULTADO: OK` de `make check`. O workflow `docs-check` do GitHub Actions verifica apenas o contrato documental; não substitui a checagem local do CAD.

## Context map

| Capítulo | Quando ler |
| --- | --- |
| [CAD](docs/context/CAD.md) | Ao mexer em montagem, parâmetros, peças, convenções ou limitações do modelo. |
| [Validação e artefatos](docs/context/TESTS.md) | Ao configurar FreeCAD, validar mudanças ou regenerar modelo, BOM e relatório. |

## Mapa da documentação

- [Design](docs/design.md): objetivos, decisões e contas históricas do protótipo. Os alvos do rascunho não são resultados medidos.
- Para novas decisões estruturais, use ADR em `docs/adr/`; para novas mudanças de comportamento observável, use Spec em `docs/specs/`. Reserve o identificador com `scripts/docs-reserve`.
- Não edite os índices gerados à mão; após alterar ADRs ou Specs, atualize-os com `python3 scripts/docs-check --emit-index`.
