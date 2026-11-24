# Living World Architecture — 5.0.0rc1

## Contratos de execução
| Módulo | Entrada → saída | Validação | Limite |
|---|---|---|---|
| `core`, `domain` | seed + eventos com intervalos de evidência → estado puro | projeto, identidade, tempo, ator, referências, esquema | sem entendimento semântico da prosa |
| `ledger` | rascunho + decisão + revisão → journal SQLite, HEAD, snapshots | SHA-256, CAS, transação, UNIQUE, replay, readback | apenas execução sintética |
| `characters` | perfil, fato, transmissão, vínculo → memória individual | audiência e fonte, ator, identidade, classificação | psicologia textual requer direção |
| `chronos` / `world` | relógio, rotas, velocidades, agenda → propostas, viagem, estoque | duração, origem/destino, causa, ator, tempo | sem modelagem física planetária |
| `arcane` | autoridade inicial + demonstração → registro de capacidades | escolha original, ausência de restrição, primeira regra TIME STOP | efeito específico requer prova/revisão |
| `conflict` | objetivo, terreno, estratégias e recursos → alternativas ordenadas | viabilidade, vantagem demonstrada, resultado não imposto | não é simulador tático |
| `story` | estados e dependências, escolhas, prosa → transições e alertas | não reabre mesmo arco concluído; zero ou três alternativas, ação livre | sem nota estética |
| `context` | estado verificado → visão limitada, quente/morna/fria | sem segredo de direção, sem NPC local desconhecido | isolamento lógico; operador com acesso ao SQLite tem acesso integral |
| `legacy` | pacote v4.6 + manifesto → estado histórico, registro de entidades | todos os hashes, checkpoint e cadeia de rascunhos | ponte somente leitura, sem transcrever eventos históricos no journal v5 |
| `cli`, `benchmark` | comandos e fixtures → recibos e métricas | operação local real e restauração | nenhuma narrativa gerada automaticamente |

## Ciclo
Recuperar HEAD em transação de leitura → registrar intenção inicial real → produzir texto e delta pelo narrador externo → validar eventos/arquivar texto literal e opções → ler de volta → receber decisão e aprovação reais + revisão → validar versão esperada → promover em transação única (journal, índice literal, HEAD, snapshot a cada 25 revisões) → replay independente → emitir recibo. A escolha recebida após o rascunho é a intenção para a próxima cena, **não** executa o próximo ato. Rascunho pode ser rejeitado/superado por disposição imutável; não sobrescrever fato ou texto anterior.

O journal é autoridade local sintética; HEAD e snapshots são projeções reconstruíveis. Cada lote possui sequência e hash encadeado; eventos têm IDs e posição no lote, ator, minuto, origem por intervalo da prosa, intenção, canal. Não duplicar a autoridade. FTS5, quando disponível, mantém índice textual transacional (fallback tabela SQLite); a API de busca usa substring exata, não embeddings; auditoria verifica índice contra prosa. Recuperação quente = HEAD + última prosa + escolha + pendências; morna = últimas cinco referências; fria = trechos de até cinco correspondências. Estado do jogador não inclui agenda/verdades de direção. Fatos de conhecimento são classificados, com acesso e confiabilidade. O registro de feedback guarda aprovação e escopo, não altera políticas automaticamente.

Planejar agendas não muda HEAD; ações de mundo só se tornam fatos ao serem encenadas/registradas e aprovadas. Agendas vencidas retornam como propostas atrasadas sem retroagir tempo. A simulação avança pelo tempo narrativo, nunca pelo relógio do computador. Atlas objetivo, descobertas e rotas provadas são distintos. A base original inclui geografia e sistemas de magia, preservados; o núcleo v5 não deduz métricas ausentes.

## Limites técnicos e literários
O ambiente de execução é local confiável, não servidor multiusuário. Um operador malicioso com acesso ao DB pode remover gatilhos e reescrever hashes; não é assinatura criptográfica de identidade. Conferência de fonte real do usuário e equivalência semântica texto/evento é obrigação do operador. A CLI não captura mensagens do ChatGPT. O replay atual verifica a cadeia inteira; snapshots não aceleram a reconstrução ainda. Para arquivos grandes, medir custo antes de otimizar. Nenhum classificador infere personalidade, amor, verdade do rumor ou qualidade estética só pela prosa. Economia/política são demonstradas em estruturas e agendas sintéticas; modelos abrangentes de clima, demografia, guerra, ecossistemas, aprendizado arcano e IA generativa não estão concluídos. Os testes de prosa são alertas consultivos. As implementações v4.6 continuam disponíveis sem alteração.

## Delta RC2
`direction` usa estado recuperado com hash e produz storylets e estratégias privadas, condicionadas por local, atores, fatos, tramas, intenção e variedade; não gera prosa nem realiza efeitos. `world` reserva recursos em projeção descartável. `characters.learn` valida entrega remota por rota e tempo. `context` restringe atlas e dependências públicas; `ledger.resume` coteja HEAD com journal e fontes frias. `chronos` alinha dia da semana à época 843. `story.voice_probe` é diagnóstico lexical consultivo. Sem mudança na autoridade histórica ou formato do journal. Patch de conexões SQLite legado separado da distribuição congelada.
