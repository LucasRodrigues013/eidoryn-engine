# EIDORYN 5.0.0 RC2 — auditoria incremental (24/11/2026)

**Estado: candidata de laboratório; homologação de produção bloqueada.** A missão não autoriza ativação, promoção de capítulos, alteração do HEAD, wiki ou escrita no projeto Crônicas. A v4.6 permanece o motor editorial apontado pelo Drive. `main` remoto permanece 19299bfe; baseline candidata `engine/v5-rc1` 46e2a210; PR #1 aberto. Árvore de código RC1 05597c338abb1dc9e987a59947eb2253336037d9, reproduzida no ambiente local a partir do Git histórico. A entrega remota, se realizada, tem recibo próprio, sem inferir que a publicação equivale à ativação.

## 1. Inventário e autoridade recuperados

- Drive privado: MOTOR_ATIVO (4.6.0; 10/11/2026 23:49 UTC), HEAD (rev001; 10/11 18:18 UTC), checkpoint (10/11 18:16 UTC), índice de rascunhos (10/11 22:53 UTC). IDs/URLs constam de `docs/audits/SOURCES.md`. Hashes de leitura atual em `evidence/rc2-source-check.json`; arquivo HEAD e checkpoint coincidiram com o legado congelado. ZIP v4.6 SHA256 73a894a9ca304dc75461bea594c62c66d34f5cf8b5dddcc7d8eafa86b13170d9 conferido contra MOTOR_ATIVO. 179 registros do manifesto, 306 IDs únicos. A lista `HEAD.drafts_not_canon` vazia é histórica; o índice vigente confirma cap002–004 rascunhos. Não reconciliar por promoção. Cap001 rev001; último ponto narrado de rascunho 20 Brotar 843 20:47; dia 5 sem decisão registrada.
- GitHub privado: main, branch RC1 e PR #1 consultados. Não havia branch posterior no resultado. Pasta raiz Drive consultada, com RC1 e pastas legadas. Não se afirma busca exaustiva de conversas, histórico de arquivos excluídos ou todo o Drive. Política e autoridade mantidas; nenhum serviço de execução permanente.
- Legado funcional: atlas v4.6 (16 itens de hierarquia; 2 autoridades separadas; sem rotas medidas nesse arquivo), 13 dossiês sociais com objetivos e vozes (5 canon, 5 draft, 3 lore), 6 arcos editoriais, índice causal cap004 (12 eventos, 4 vínculos rastreáveis); fontes derivadas, não fatos novos. Atlas, poderes, contratos, arquitetura anterior e todos os arquivos manifestados preservados. Não preencher distâncias, emoções ou biografias ausentes. Dossiês com campos presentes não certificam qualidade psicológica. A fonte de poderes original está em `eidoryn-engine/data/policies/power_contract_v4_2.json`; o bridge confere nomes e devolve o contrato completo, inclusive DRAGON LORD. Cinco autoridades preservadas; três alternativas padrão + ação livre; terceira pessoa próxima, sem fórmula de missão. A v4.6 permite cenas sem bifurcação e instruções explícitas do autor sobre formato; não transformar descanso em falha.
- Crônicas: somente leitura. README main blob 110428d22eeb6404022b2c0c94555b6ee898b530, `docs/livro-vi-literary-quality-r24.md` blob c96ff1f6b91a67e54459debccb474048b572a469. Transferência metodológica: HEAD vivo, literal como evidência, alerta de bastidores, variação de cadência, interesse/obstáculo/ação/consequência, vozes e autonomia, revisão humana sem notas automáticas. A política editorial específica daquele universo (inclusive número de escolhas, personagem, poder e armazenamento) não é importada. A matriz RC1 de WORLDROOT continua referência; não reexecutamos testes/CI nem lemos todo seu histórico nesta rodada.

## 2. Cross-check de referências públicas

| Fonte (consultada nesta rodada) | AS-IS RC1 | TO-BE efetivo/limite |
|---|---|---|
| [Ink](https://github.com/inkle/ink) | escolha/estado separados, parcial | manter Python e agência; não adotar linguagem de scripting |
| [Storylets — Emily Short](https://emshort.blog/2019/11/29/storylets-you-want-them/) | arcos/propostas, parcial | `direction.prepare`, pré-requisitos e consequências candidatas; não é texto executado automaticamente |
| [Generative Agents](https://arxiv.org/abs/2304.03442) | memória e agendas, parcial | `actor_strategies` consulta objetivos, memória, local e recursos; reflexão semântica e agentes generativos não adotados |
| [Microsoft Event Sourcing](https://learn.microsoft.com/en-us/azure/architecture/patterns/event-sourcing) | journal/replay/backup validado | validar HEAD/índice literal no resume; manter SQLite |
| [Hypothesis Stateful Testing](https://hypothesis.readthedocs.io/en/latest/stateful.html) | unittest, sequências e propriedades manuais | regressões e sementes; não declarar uso do pacote Hypothesis |
| [OpenAI Evaluation Best Practices](https://developers.openai.com/api/docs/guides/evaluation-best-practices) | alertas, parcial | rubrica transparente, amostras e regressões; sem API paga |
| [Story Evaluation Survey](https://arxiv.org/abs/2408.14622) | avaliação literária humana pendente | diferenciar coerência técnica, voz, experiência e mérito; amostras ilustrativas não certificam literatura |
| [GitHub Actions](https://docs.github.com/en/actions) | ausente CI RC1 ativa | não habilitar sem franquia/permissões verificadas; CLI offline |
| [Game Knowledge Management System](https://doi.org/10.3390/systems14020175) | contratos de dados, parcial | direção estruturada sobre estado, sem pipeline LLM obrigatório ou garantia de qualidade semântica |

## 3. Diagnóstico e alterações concretas

| Falha ou oportunidade | Evidência baseline / impacto | Implementação / teste |
|---|---|---|
| Visão pública expunha campos de atlas e referências reservadas de threads | `context.player_view` copiava objetos completos; reproduzido com `secret`, `secret_arc`; localização de NPC conhecido não equivale a observação | allowlist de atlas, dependências públicas e participantes conhecidos, retirar candidatos locais não observados do pacote público (a direção ainda os pode consultar); `test_reserved_context`, `test_known_npc_location_is_not_witnessed_by_default` |
| Agenda não verificava recursos na proposta | `world.propose` retornava delta negativo sem estoque; risco de escolhas inviáveis | bloqueios de estoque, conhecimento, dependência, duração declarada; reserva em projeção descartável; `test_unfunded_and_competing_agendas`; não é scheduler multiagente completo |
| Propagação instantânea de relato remoto | `characters.learn` exigia emissor com memória mas não local/tempo | relato local ou rota e tempo de entrega demonstráveis; `test_news_travel`; outros meios exigem representação futura, não restrição de poderes |
| HEAD autocoerente, mas divergente do journal; índice de busca adulterável | `resume` verificava hash do estado isoladamente e não conferia trecho frio | cotejo do estado com journal/Genesis e hash da fonte fria; `test_hot_projection_tamper`, `test_cold_index_tamper`; auditoria integral ainda necessária; não é proteção criptográfica contra operador hostil |
| Dia da semana deslocado | `decode` usava época absoluta ano 0, mas worldpack define 1 Brotar 843 como Luar | offset de época, `test_calendar_epoch_matches_legacy`; minutos e hash de estado não mudam |
| Direção genérica e estratégias externas | v4.6 tem arcos e motivos, RC1 não selecionava oportunidades no ledger | `direct`/`direction.prepare`, storylets por localização/atores/fatos/threads, tags de intenção, variedade consultiva, limite e HEAD; `actor_strategies` considera objetivo próprio, recursos, conhecimento, local e duração; testes de direção, segredo, estratégia e intenção |
| Vozes e poderes em texto | heurística só cobria CREATION, sem diagnóstico vocal | `voice_probe` com abstinência em ambiguidade; avisos para expressões de nerf de cinco autoridades, contrato fonte e DRAGON LORD; testes específicos; julgamento humano não substituído |
| Conexões não fechadas | baseline: 7 ResourceWarnings (5 durante suíte, 2 na saída). `with sqlite3.connect` faz commit/rollback mas não fecha; replay não encerrava em exceção. Rastreamento de alocação confirmou 2 avisos residuais em `scripts/upgrade_catalog_v4.py:28–29`. | `patches/legacy-sqlite-close.patch`: `closing`, `db_session`, proteção em exceções; aplicada **em cópia isolada**, 203/203, sem ResourceWarning emitido; não modificar 179 arquivos do manifesto congelado. Patch não ativado no legado oficial. |

## 4. Arquitetura AS-IS → TO-BE

RC1: seed → reducer → journal SQLite → HEAD/snapshots → resume; agendas simples e estratégias declaradas → propostas. RC2 preserva o mesmo fluxo e formato de journal, insere validação de recuperação quente/fria e seleção privada de storylets/estratégias → narrador externo → mesmo ciclo de aprovação. `direct` retorna apenas propostas, com hash/revisão da base; não gera prosa. Simulação permanece orientada por calendário, jamais pelo relógio real. Dependências Python novas: zero. Não há Supabase, daemon, embedding obrigatório ou CI acionada. Agendas avaliam recursos cumulativos e condições na projeção, não reservam recursos no HEAD antes da aprovação; duração não implica cronograma detalhado ou intervalos de trabalho. Prioridade lexical em empates não é otimização global. `intent_tags` usa correspondência de tokens, não interpretação semântica. A memória de NPCs permanece evidencial, não um mecanismo psicológico generativo.

## 5. Testes e resultados

`evidence/rc2-baseline.log`: RC1 44/44, 2.005s. `rc2-legacy.log`: original 203/203, 2.338s, avisos. `rc2-legacy-hotfix.log`: 203/203, 2.507s, sem avisos de conexão. `rc2-tests.log`: 61/61, 2.421s, 17 novos testes, todos os 44 existentes preservados. `rc2-connection-trace.log`: rastreamento de duas conexões residuais antes da correção final. `rc2-benchmarks.json`: 30/100/365/365 dias com sementes 17/37/71/99, 64/211/768/768 eventos, produção 47/130/548/551, replay/backup OK, sem campanha oficial. `rc2-compatibility.json`: banco RC1 efetivo de 3 revisões (1 evento e 3 escolhas) aberto na RC2, hashes idênticos; não certifica todo banco antigo, especialmente relatos remotos sem prova agora rejeitados. `rc2-source-check.json`: recuperação/manifesto. Compileall concluído. Suítes usam unittest; sem alegação de CI remota, Hypothesis instalado ou runtime narrativo real. As simulações são de produção/agenda simples, não simulação de toda civilização.

### Cobertura dos 25 cenários (estrutura ≠ experiência literária)

| Caso | Evidência | Limite |
|---|---|---|
| 1 Retomada nova conversa | RC1 20 + compatibilidade | nova conversa real pendente; reabertura local testada |
| 2 Acontecimentos antigos | RC1 20, cold_index_tamper | busca literal e hash, sem relevância semântica ampla |
| 3 Fichas | RC1 04–05, 13 dossiês | profundidade incompleta |
| 4 Voz | blinded_voice_diagnostic | 3 falas com marcadores conhecidos, 1 ambígua; não é avaliação cega humana |
| 5 Relacionamentos | RC1 10 | evidência de mudanças, psicologia profunda pendente |
| 6 Cotidiano | storylets_are_selective, intent_relevance | propostas de descanso/conversa, não capítulo jogado |
| 7 Exploração | RC1 08, discovery_and_feedback | deslocamento e descoberta com prova |
| 8 Civilização antiga | RC1 16, storylets_require_known_fact | pista/trama, arqueologia narrada pendente |
| 9 Negociação | RC1 12, antagonist_uses_own... | estratégia plausível; negociação literária pendente |
| 10 Economia | RC1 14, unfunded_and_competing, benchmarks | estoque simples, não macroeconomia |
| 11 Facções | RC1 14/12 | dados e estratégia, diplomacia multi-facção abrangente pendente |
| 12 Autonomia NPC | RC1 13 + director_integrates_npc_plan | propostas, promoção separada |
| 13 Antagonistas inteligentes | antagonist_uses_own... | não simula aprendizado contínuo sem narrador |
| 14 Poderes criativos | RC1 11, dragon_lord_full_command | demonstrações e proteção estruturais |
| 15 Combate | RC1 12 | seleção de estratégia; combate completo não implementado |
| 16 Escolhas divergentes | RC1 duplicate_options, 22 | diferenças textuais, não prova contrafactual longa |
| 17 Ação livre | RC1 03 | fonte autoral ainda operador confiável |
| 18 Mistério interligado | RC1 15/16, storylet deps | não gera pistas automaticamente |
| 19 Consequência tardia | RC1 overdue + benchmarks | agenda e atraso |
| 20 Falha persistência | RC1 19/23/25/27 | SQLite local |
| 21 Duplicidade/concorrência | RC1 21/24 | local, não distribuído |
| 22 Migração versões | rc2-compatibility e patch legado | somente cópia sintética, sem migração oficial |
| 23 Tempo/deslocamento | RC1 08/09, calendar_epoch, news_travel | métricas fornecidas, sem preencher atlas ausente |
| 24 Conhecimento | RC1 06/07 + reserved_context/news_travel | filtragem lógica, não proteção do arquivo contra operador |
| 25 Contradições/cânone | RC1 28/29 + hot_projection_tamper | sem mudança de campanha |

A numeração da lista do autor agrupa 25 requisitos, inclusive falhas e migração; o mapeamento acima é por capacidade e não declara 25 novos testes independentes. Exemplo de produção de prosa e avaliação real de satisfação pendentes.

## 6. Backlog priorizado

P0: autenticar a origem literal da decisão (não apenas `id` e `source` fornecidos pelo operador); migrar rev001 somente em cópia e com prova de equivalência; reler cadeia de rascunhos e solicitar ratificação autoral separada quando for jogar; integração explícita ChatGPT→CLI→Drive e readback de turno; nunca ativar sem autorização. Alto impacto/risco, dependência de acesso real e decisão autoral. P1: review autoral de cenas comparáveis; catálogo de personagens por evidências e voz; objetivos, fatos, circulação de informação e agendas por região; rotas medidas; efeitos econômicos, diplomacia, ecologia; revisão semântica de poderes e agência; avaliar storylets em sessão longa isolada. P2: medir recuperação por tamanho, perfil de replay e snapshots; otimizar apenas se necessário; CI manual somente após verificar franquia. Sem simulação onisciente, sem alteração retroativa e sem pipeline de API obrigatória. A arquitetura computacional não autentica mensagens nem gera romance. Gates de produção e 90 pontos não cumpridos.

## 7. Rollback e registro

Consultar `docs/operations/MANUAL_V5.md` e `docs/operations/PROMPT_RETOMADA_V5.md`. Reverter código para RC1 ou main sem reset/force-push de branches. Bancos de teste criados com novos campos RC2 podem não ser legíveis pela RC1; usar backup anterior da RC1, nunca downgrade destrutivo. O formato do journal permanece `5.0.0rc1`; a versão do aplicativo é `5.0.0rc2`. Relatos históricos sem rota e outros registros adversariais podem falhar em validações novas, por desenho; inspeção manual antes de migração. Não alterar `MOTOR_ATIVO` nem HEAD oficial. Patch legado só em cópia de trabalho nova. Revisões técnicas/editoriais realizadas pelo mesmo assistente, não especialistas independentes.
