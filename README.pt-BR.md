<div align="center">

<img alt="nonhuman — Agent-first coding mode" src="assets/banner-dark-v2.jpg" width="100%">

**Modo de codificação agent-first, empacotado como skill nativa para o DeepSeek Harness (DSH).**

[![DeepSeek Harness](https://img.shields.io/badge/DeepSeek_Harness-skill-C8FF2E?style=flat-square&labelColor=111114)](#usar-no-dsh)
[![Licença: MIT](https://img.shields.io/badge/License-MIT-27272A?style=flat-square&labelColor=111114)](LICENSE)

[English](README.md) | **Português (Brasil)** | [README do upstream](README-upstream.md)

</div>

---

Este fork comunitário adapta o [`nagisanzenin/nonhuman`](https://github.com/nagisanzenin/nonhuman) **v1.2.0** para o **DeepSeek Harness (DSH)**. A skill é instalada como `<diretorio-de-skills-do-dsh>/nonhuman/SKILL.md`, pronta para `/nonhuman` ou para invocação automática pelo modelo.

> [!NOTE]
> A skill canônica do upstream permanece intacta. A cópia DSH altera apenas a regra `Small tool output`, para dar uma forma de limitar a saída que funcione tanto em shells POSIX quanto no PowerShell do Windows. Os resultados de benchmark abaixo são medições do upstream para a skill canônica, não um novo benchmark feito no DSH.

## Instalação

Requisitos: **Python 3** (somente biblioteca padrão; recomendado 3.10+) e **Git** (ou baixe o ZIP e rode o instalador da pasta extraída).

### Windows (PowerShell)

```powershell
git clone https://github.com/Miguel156/Nonhuman-Skill-for-DSH.git
cd nonhuman
python dsh\install.py
```

### macOS / Linux

```bash
git clone https://github.com/Miguel156/Nonhuman-Skill-for-DSH.git
cd nonhuman
python3 dsh/install.py
```

O destino padrão é `$DSH_SKILLS_DIR`, depois `<DSH_HOME>/skills`, depois `~/.dsh/skills` (`%USERPROFILE%\.dsh\skills` no Windows). O instalador substitui somente `<destino>/nonhuman`; as demais skills são preservadas.

```text
--project          instala em <diretorio-atual>/.dsh/skills (rode na raiz do projeto)
--dest <dir>       diretório de skills explícito
--dry-run          mostra o plano sem escrever arquivos
```

## Usar no DSH

Abra uma nova conversa no DSH ou continue uma conversa existente e invoque a skill explicitamente:

```text
/nonhuman
```

O DSH também lista `nonhuman` como uma skill invocável pelo modelo. Como a descrição cobre tarefas de implementação, correção de bugs e refatoração, o modelo pode carregá-la automaticamente nesses casos. A skill é instalada globalmente no diretório de skills do usuário, então fica disponível em todas as conversas. O DSH monitora os diretórios de skills e atualiza o catálogo sem reiniciar.

Verificação local: no Windows, com DSH Desktop NEXT (DSH 0.3.0-rc.2, Python 3.14), após instalar a skill ela apareceu no catálogo do DSH sem reiniciar o aplicativo.

## Verificar

```powershell
python dsh\verify.py
```

```bash
python3 dsh/verify.py
```

Use `--dest <dir>` ou `--project` para verificar uma instalação feita com a opção correspondente do instalador.

O verificador roda **19 checagens offline** e nunca modifica a skill instalada:

- layout `<raiz>/nonhuman/SKILL.md`, frontmatter `name`/`description` e invocação pelo modelo/usuário habilitadas;
- presença das quatro seções de regras e da orientação de saída compatível com PowerShell;
- hash canônico do upstream v1.2.0, payload DSH sincronizado e a afirmação de que só a regra de saída documentada difere;
- instalação limpa com `--dest`, idempotência ao reinstalar, preservação de skills não relacionadas, `--dry-run`, `--project`, `DSH_SKILLS_DIR` e fallback por `DSH_HOME`, tudo em diretórios temporários.

Não há requisições de rede nem chamadas a modelos. O CI roda as mesmas checagens em Ubuntu e Windows com Python 3.12 em [`.github/workflows/validate-dsh.yml`](.github/workflows/validate-dsh.yml).

## O que o adaptador DSH adiciona

| Caminho | Função |
|---|---|
| [`dsh/sync_skill.py`](dsh/sync_skill.py) | Fixa o upstream v1.2.0 e gera o payload DSH; `--check` verifica se está sincronizado |
| [`dsh/skills/nonhuman/SKILL.md`](dsh/skills/nonhuman/SKILL.md) | Payload DSH gerado (não edite à mão) |
| [`dsh/install.py`](dsh/install.py) | Instala a skill no layout de skills de filesystem do DSH |
| [`dsh/verify.py`](dsh/verify.py) | Roda as 19 checagens offline |
| [`.github/workflows/validate-dsh.yml`](.github/workflows/validate-dsh.yml) | CI do adaptador em Ubuntu e Windows |
| [`README.md`](README.md) | Guia principal em inglês |
| [`README-upstream.md`](README-upstream.md) | README original do upstream, preservado |

Somente uma frase é adaptada. O upstream diz:

> Use quiet flags (`-q`), `| tail -n 30`, `| head`, grep for failures; never dump whole files, trees or logs, and never cut off the failing line.

O payload DSH diz:

> Use quiet flags (`-q`), grep for failures, and bounded output (`| tail -n 30`/`| head` on POSIX; `Select-Object -First 30`/`-Last 30` in PowerShell); never dump whole files, trees or logs, and never cut off the failing line.

Todo o resto do payload DSH é idêntico byte a byte à skill do upstream depois de reverter essa regra. O `skills/nonhuman/SKILL.md` do upstream, `.claude-plugin/`, `.codex-plugin/`, `plugin.json`, `rules/`, benchmarks e as demais integrações de agentes continuam no fork e inalterados.

### Hashes de integridade

| Arquivo | SHA-256 (com quebras de linha LF) |
|---|---|
| Skill canônica do upstream `skills/nonhuman/SKILL.md` (v1.2.0) | `b9cc1de7af4a9443f839134748f564b4df16a676afb1640115b7b654f9b843da` |
| Payload DSH gerado `dsh/skills/nonhuman/SKILL.md` | `e3565e0ddb8275139cb062172d97bfccb8b40ef2cc103bdd2491c212a0205635` |

O instalador grava o `SKILL.md` instalado com quebras de linha LF, então o SHA-256 dele corresponde à tabela em qualquer plataforma. O Git no Windows ainda pode fazer checkout dos arquivos do repositório com CRLF; os hashes acima são dos bytes normalizados para LF.

## Evidências de benchmark do upstream

O projeto upstream relata menor custo faturado por resultado correto e seguro em tarefas held-out do SWE-Bench Pro:

| Execução do upstream | Custo faturado | Chamadas ao modelo / execução | Resolvidas |
|---|---:|---:|---:|
| Claude Opus 5.5 (Claude Code) | `0,82×` (`−18%`) | 11,2 vs 13,7 | 16/16 vs 16/16 |
| Gemini 4 Neon XHigh (Antigravity CLI) | `0,77×` (`−23%`) | 20,6 vs 28,2 | 16/16 vs 16/16 |
| DeepSeek V4.1 Flash-1214 (Claude Code) | `0,70×` (`−30%`) | 24,7 vs 32,6 | 13/16 vs 12/16 |

Esses são os números do projeto upstream para a **skill canônica v1.2.0**, não resultados medidos no DSH. Tabelas completas, metodologia, limites, dados brutos e o leaderboard da comunidade estão em [`README-upstream.md`](README-upstream.md#benchmarks), [`results/`](results/) e [`CONTRIBUTING.md`](CONTRIBUTING.md). Um benchmark pareado e honesto no DSH (mesmo modelo e configurações, com e sem a skill) é bem-vindo como contribuição da comunidade.

Reproduza as checagens do upstream usando apenas a biblioteca padrão:

```bash
python3 scripts/verify.py
python3 scripts/verify.py \
  --runs results/real_deepseek_1214/billed_runs.csv \
  --grades results/real_deepseek_1214/grades_ds_1214.jsonl \
  --cache-write 1.0 --cache-read 0.02 --output-weight 4.0
```

## Atualizar a partir do upstream

```bash
git remote add upstream https://github.com/nagisanzenin/nonhuman.git   # uma vez, se faltar
git fetch upstream
git merge upstream/main
python dsh/sync_skill.py --check
```

O `dsh/sync_skill.py` falha de propósito se `skills/nonhuman/SKILL.md` mudar, porque o hash está fixado no upstream v1.2.0. Depois de revisar, atualize `UPSTREAM_VERSION`, `UPSTREAM_SHA256` e a adaptação se necessário; regenere com `python dsh/sync_skill.py`; atualize os hashes e o texto de benchmark nos READMEs; e rode `python dsh/verify.py` novamente.

## Licença e créditos

Licença MIT, `nonhuman` original de Quan Duong ([`nagisanzenin/nonhuman`](https://github.com/nagisanzenin/nonhuman)). Veja [`LICENSE`](LICENSE). Os arquivos do adaptador DSH são distribuídos sob a mesma licença MIT.
