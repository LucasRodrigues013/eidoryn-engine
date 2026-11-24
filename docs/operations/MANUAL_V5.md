# Manual operacional (candidata 5.0)

**História oficial bloqueada.** Regras em `config/author_policies.json`, textos originais em `docs/` e `eidoryn-engine/`. Comandos executáveis offline na raiz com `PYTHONPATH=src`.

## Ler a história sem escrever
`python -m eidoryn recover-legacy . --summary` valida arquivos e classifica os registros. Sem `--summary`, produz o pacote histórico integral para operador autorizado, não para apresentação ao personagem. Antes de uso oficial em outra conversa, reler Drive HEAD, checkpoint, eventos, texto literal e índice de rascunhos atuais; comparar hashes. Não use somente o snapshot anexado. O HEAD histórico aponta capítulo 1; cap002–004 são rascunhos. Nunca assumir aprovação da última escolha de cap004.

## Laboratório sintético
Crie `lab.sqlite` com `init-synthetic lab.sqlite fixtures/synthetic.json`. `intent lab.sqlite intent.json` registra somente a primeira intenção (`id`, `source`, `literal`) proveniente de mensagem real em uso futuro, ou fixture explícita nos testes. O contrato de `archive lab.sqlite draft.json`: `id`, `project:eidoryn`, `classification:RASCUNHO`, `base_revision`, `base_hash`, `intent_ref`, `prose`, `director_prose` opcional, `events`, `options`. Use `head` para obter revisão/hash. Eventos: `id`, `kind`, `actor`, `at` em minuto narrativo, `data`, `span` intervalo [início,fim) em caracteres Unicode, `channel` opcional (`player`/`director`), `intent_ref` exigido para atos do jogador. Payloads e exemplos estão nos testes. Opções: zero ou três objetos `id,intent,consequence` distintos; ação livre implícita. Não invente uma intenção para o leitor. `archive` valida e devolve hash, não modifica HEAD.

`promote lab.sqlite ID choice.json review.json` exige escolha explícita (`id`, `source`, `literal`, `option`, `approve:true`, `free_text` se livre) e revisão (`source`, `approved:true`, `notes`). `option` = ID apresentado, `free` com texto literal, ou `continue` sem alternativas. A escolha fecha o rascunho e fornece intenção seguinte, não cria próximo episódio. Repetir a mesma operação devolve recibo idempotente. Operações divergentes ou revisão obsoleta são rejeitadas.

`resume lab.sqlite [--query TEXTO]` recupera contexto projetado. `--director` é reservado ao operador local, sem garantia de controle de acesso. `plan-world lab.sqlite MINUTO` retorna propostas; a passagem do tempo real não as realiza. `dispose lab.sqlite ID REJEITADO|SUPERADO FONTE MOTIVO` arquiva decisão sem avançar HEAD. `audit` replay integral e SQLite integrity_check. `backup lab.sqlite OUT.sqlite` cria cópia nova, não sobrescreve, abre de modo independente e verifica replay; restaurar abrindo a cópia com `audit` e `resume`. Antes de substituir banco, conservar original. Nunca copiar DB ativo manualmente ignorando WAL.

## Validação
`python -m unittest discover -s tests_v5 -v`; `python -m compileall -q src tests_v5`; suíte antiga: na pasta `eidoryn-engine`, `PYTHONPATH=engine:. python -m unittest discover -s tests -v` (dependências legadas). Consulte logs, hashes e benchmarks em `evidence`. Não interprete os cenários como episódios da campanha. Prosa de teste é fixture, não certificado literário. Para teste guiado de ciclo completo, `python -m unittest discover -s tests_v5 -v` executa três ou mais ciclos, rejeições, concorrência, rollback e backups em temporários.

## GitHub e custos
Não tornar público. Não dar permissão de escrita a jobs. Não executar processos permanentes. O pacote não contém workflow automático v5. A eventual CI manual deve instalar as dependências legadas apenas se necessário; validar com a franquia real do plano antes de ativar. Nenhuma API paga é necessária para o runtime novo. GitHub privado é versionamento de código/backup, não prova de gravação de cada turno. Para cada gravação externa futura: verificar HEAD remoto, revisão/hash, gravar todos os objetos, ler de volta, avançar HEAD por último, ler HEAD novamente. Se falhar: **PERSISTÊNCIA EXTERNA PENDENTE**; preservar pacote recuperável. Não usar ChatGPT como daemon.

## RC2 — operação incremental

A branch candidata não ativa a campanha. Após `resume` e `audit` do banco de laboratório, use `python -m eidoryn direct lab.sqlite request.json`. Exemplo de envelope (somente em fixture sintética já iniciada no local indicado):
```json
{"intent":"Descansar","location":"test_a","storylets":[{"id":"pause","kind":"rest","location":"test_a","actors":[],"known_facts":[],"threads":[],"pitch":"Uma pausa à margem","consequences":["repouso"],"priority":2,"intent_tags":["descansar"]}],"recent":["conversation"],"limit":4}
```
`opponent_plans` opcional: mapa de IDs de NPCs para estratégias (campos `id,goal,location,requires,known_facts,duration,risk,urgency,action`). Todas são propostas privadas, com `basis` HEAD e `recorded_intent_ref`. Não confundir texto de intenção da consulta com escolha autenticada. `schedule` aceita `requires` (IDs de agendas existentes), `duration` em minutos, `known_facts` (IDs existentes). `learn` remoto aceita `delivery:{route,means,depart}` e valida distância/tempo. Não inventar rotas ou comunicação mágica ausente. As durações de agenda são declarativas, não simulação física completa.

Verificar `git apply --check patches/legacy-sqlite-close.patch` na raiz; aplicar somente em cópia descartável (não na distribuição congelada). Rodar suíte legada com `PYTHONPATH=engine:. python -W always::ResourceWarning -m unittest discover -s tests -q`. O patch corrige conexões, não migra dados. Para rollback, voltar à branch RC1 e ao backup RC1, sem force-push ou downgrade destrutivo. O journal mantém versão de formato anterior; bancos RC2 com campos novos não são garantia de compatibilidade reversa. Não mudar MOTOR_ATIVO, HEAD, wiki ou rascunhos. Gates em `docs/audits/HOMOLOGACAO_RC2.md`.
