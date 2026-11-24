# Homologação técnica candidata 5.0.0rc1
**Resultado: IMPLEMENTADO E TESTADO EM LABORATÓRIO; HOMOLOGAÇÃO DE PRODUÇÃO BLOQUEADA.**

203 testes originais v4.6 reexecutados e aprovados (avisos ResourceWarning legados de SQLite); 44 testes v5 aprovados. Logs em `evidence/`. Não somar como 247 cenários independentes; há sobreposição. 30 benchmarks funcionais solicitados correspondem aos métodos `test_01` a `test_30`, mais regressões adversariais e propriedades. Benchmark 10/100/350 dias em bancos temporários: 22/211/736 eventos, 3/21/71 revisões, 10/100/350 ações de mundo, estoques 10/100/350, replay/restauração OK; tempos medidos em JSON. 2.000 datas aleatórias com seed fixa. Concorrência com duas threads, uma promoção e um conflito. Falha injetada entre journal e atualização HEAD, rollback e nova abertura. Backup SQLite independente verificado. Nenhuma história oficial criada.

## Preservação e diferenças
| Antes v4.6 | Candidata v5 |
|---|---|
| Arquivos, atlas, 306 entidades, regras, 203 testes | 180 arquivos originais intactos, mesmos testes aprovados, recuperação read-only |
| HEAD Drive e rotinas auxiliares | autoridade original intocada; laboratório com journal/hash/versão CAS e projeções |
| Persistência dependente de operação explícita | transação local única e readback independente, idempotência, backup restaurado |
| Agenda/propostas e continuidade | eventos tipados, agenda vencida recuperável, origem e relógio verificáveis |
| Validação de opções e prosa | três opções ou zero + livre, autorização, estados de fios, avisos consultivos |
| Memória em arquivos | contexto seletivo e índice literal, fatos/audiências, relações e feedback |

## Gates
- Preservação byte a byte, isolamento, execução, regressões sintéticas, backup/replay: aprovados localmente.
- Revisão multidisciplinar: revisão do mesmo assistente sob perspectivas técnicas e editoriais, **não agentes independentes**. Não confundir testes com julgamento de leitores humanos.
- Correções desta rodada: agenda vencida e autor inválido; rumor não equivale a observação; NPC não conhecido não vaza; personalidade inválida; disposição idempotente; índice literal íntegro. Evidências por testes.
- Persistência oficial, integração ChatGPT, autenticação de escolhas, teste end-to-end de nova conversa, migração do journal histórico, validação editorial humana, políticas/backup remoto automatizados: pendentes/bloqueados. O motor não é um narrador generativo. O teste de reabertura de banco é uma simulação local de retomada, não nova conversa real.
- Economia, política, ecologia e demais domínios: estruturas e exemplos de agenda, não simuladores demográficos/macroeconômicos completos. Conflito ordena estratégias, não resolve combate. Mapa original preservado; não preencher métricas fictícias ausentes. Conhecimento/segredos têm proteção lógica; não RBAC/criptografia. Modelo de magia amplo mantido no legado; v5 fiscaliza cinco poderes, não simula toda interação.
- Testes de estilo meramente consultivos. Qualidade de publicação exige avaliação autoral, não nota inventada.
- Sem merge definitivo. Não alterar Drive HEAD, wiki, personagem ou rascunhos, nem repositório Crônicas. A integração de produção e uso oficial dependem de validação e autorização expressa do usuário.

A evidência de publicação GitHub/Drive, se realizada, consta do recibo de entrega; não equivale à persistência oficial de turno. A homologação não está concedida.
