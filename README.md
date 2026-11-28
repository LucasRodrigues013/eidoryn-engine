# EIDORYN — GitHub único (operação vigente)
**Autoridade única: `main` neste repositório público.** A política pública aprovada está em [PUBLICATION_POLICY.json](config/PUBLICATION_POLICY.json). EIDORYN ENGINE 6 é o padrão operacional ativo, editorial 1.7.0, com o núcleo transacional RC3 preservado; Classe 7 formal HOLD; `campaign/current/HEAD.json` é o único HEAD operacional. `checkpoints/HEAD.json` é congelado pelo manifesto v4.6 e NÃO é cursor de retomada.

- [Motor ativo](campaign/current/MOTOR_ATIVO.json) · [HEAD](campaign/current/HEAD.json) · [Retomada consolidada](campaign/current/RESUME.json)
- [Engine 6 ativo](docs/operations/ENGINE_6_ACTIVE.md) · [Prompt de retomada](docs/operations/PROMPT_RETOMADA_ENGINE_6.md)
- [Operação e autosave](docs/operations/GITHUB_ONLY.md) · [Contrato de submissão](schemas/chapter-submission.example.json)
- `PYTHONPATH=src:scripts python -m eidoryn.engine6_runtime verify` / `resume` / `prepare` / `process`. GitHub Actions valida entradas `campaign/inbox/capNNN.json`, grava em commit e avança somente o cursor narrado. O chat envia a entrada e confere o recibo; não existe leitura espontânea de chats. Preserve ratificação explícita, R1–R4, fontes e wiki. Nenhuma dependência operacional do Drive.

---
## Documentação histórica RC3 (não usar como protocolo atual)
# EIDORYN ENGINE 5.0 — Living World Architecture
**5.0.0rc3 · operação editorial aprovada · SQLite oficial bloqueado.**

Distribuição evolutiva: os 180 arquivos da distribuição v4.6 permanecem byte a byte. O manifesto legado confere 179 arquivos (não inclui a si próprio). O motor novo está em `src/eidoryn`; o motor original, incluindo atlas, 306 entidades, interface, integrações, regras, dados e testes, permanece em `eidoryn-engine/`. A versão 5 não altera a revisão 001 nem promove cap002–004.

## Evolução RC2
Direção por storylets, estratégias de NPC com recursos/objetivos/conhecimento, correções de projeção, calendário e agenda. Veja [auditoria RC2](docs/audits/HOMOLOGACAO_RC2.md), [avaliação e amostras](docs/audits/QUALIDADE_RC2.md). O patch SQLite legado está em `patches/legacy-sqlite-close.patch`: usar somente em cópia, sem modificar patrimônio congelado. RC3: operação editorial híbrida; consultar MOTOR_ATIVO vivo no Drive.

## Executar sem dependências novas
Python 3.10+ com SQLite. Da raiz, em Bash:
```sh
export PYTHONPATH=src
python -m eidoryn recover-legacy . --summary
python -m unittest discover -s tests_v5 -v
python -m eidoryn init-synthetic /tmp/eidoryn-test.sqlite fixtures/synthetic.json
python -m eidoryn resume /tmp/eidoryn-test.sqlite
python -m eidoryn audit /tmp/eidoryn-test.sqlite
python -m eidoryn backup /tmp/eidoryn-test.sqlite /tmp/eidoryn-test-backup.sqlite
python -m eidoryn audit /tmp/eidoryn-test-backup.sqlite
python -c 'from eidoryn.benchmark import run; import json; print(json.dumps([run(d) for d in (30,100,365)],ensure_ascii=False,indent=2))'
```
No PowerShell, use `$env:PYTHONPATH="src"`. Escolha caminhos novos para evitar sobrescrita. Para usar a CLI instalada, `python -m pip install -e .` é opcional (setuptools disponível). O núcleo não chama rede, API de modelos ou serviço pago. A suíte legada tem dependências próprias, listadas em `eidoryn-engine/requirements.txt`.

- [Arquitetura](docs/architecture/LIVING_WORLD_V5.md)
- [Decisão de autoridade](docs/decisions/ADR-001.md)
- [Manual](docs/operations/MANUAL_V5.md) e [prompt](docs/operations/PROMPT_RETOMADA_V5.md)
- [Inventário](docs/audits/SOURCES.md), [WORLDROOT](docs/audits/WORLDROOT_TRANSFER.md), [relatório](docs/audits/HOMOLOGACAO_RC1.md)
- [Evidências](evidence/) e [políticas](config/author_policies.json)

**Nota histórica:** a restrição anterior de publicação foi substituída pela política pública aprovada. O acesso público não modifica o conhecimento ficcional, nem autoriza publicar credenciais ou dados pessoais sensíveis. O runtime novo aceita somente modo `synthetic`. `recover-legacy` é leitura, não migração canônica. Não há integração automática entre conversas do ChatGPT e este processo Python; não alegue persistência em nuvem sem readback. Esta seção é histórica; consulte o Engine 6 ativo acima.

## RC3
Quatro escolhas substantivas e ação livre. `python -m eidoryn resume-drive PASTA --literal` confere fontes do Drive recuperadas pelo operador. [Ativação e limites](docs/operations/ATIVACAO_RC3.md).
