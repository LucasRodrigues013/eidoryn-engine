# Protocolo operacional Drive / ChatGPT v4.4

## Hierarquia de persistência

1. Google Drive, pasta EIDORYN — A SEXTA LEI: **fonte atual a partir desta implantação**.
2. `00_CONTROLE/HEAD.json`: ponteiro de revisão publicada; ler primeiro.
3. `02_ESTADO_ATUAL/{09_CHECKPOINT_CANONICO.json,03_ESTADO_DA_HISTORIA.json,04_CRONICA_DE_EVENTOS.md}`: carga corrente, espelhos do checkpoint.
4. `03_CAPITULOS/`: documentos imutáveis por capítulo; `03_CAPITULOS/rascunhos/`: sessões ainda não fechadas, sem virar cânone.
5. `04_BACKUPS/`: cópia imutável de checkpoint por revisão e hash; não sobrescrever.
6. `05_FICHAS_E_ATLAS/`: fichas de NPCs, locais, instituições e projetos com proveniência e visibilidade.
7. `06_AUDITORIAS/`: inconsistências e laudos independentes.
8. Library `/EIDORYN_A_SEXTA_LEI`: backup/espelho secundário; divergência não deve virar substituição silenciosa.
9. `08_WIKI_PUBLICACAO`: HTML congelado até autorização **ATUALIZAR WIKI**.

## FECHAR SESSÃO — preservação entre chats, sem esperar um capítulo terminar

Ler HEAD e últimos rascunhos, preparar um snapshot com `source_chat_url`, data de exportação, última cena, texto novo, decisões do leitor, NPCs, lugares, agenda sugerida, dúvidas e `sha256`. Salvar com ID único `sessao_YYYYMMDD_NNN.json/md` em rascunhos. Reler a cópia do Drive e conferir o hash, então informar `SESSÃO SALVA COMO RASCUNHO`. Não incrementa `revision`; não altera o mundo canônico. Um novo chat usa esse rascunho para continuar a cena sem inventar o resto.

## FECHAR CAPÍTULO — publicação em duas fases com HEAD por último

1. Ler HEAD + checkpoint atual + últimos rascunhos e conferir `expected_revision`. Se divergirem, interromper e conciliar manualmente, nunca sobrescrever.
2. Confirmar que o usuário encerrou o capítulo; validar poderes, ações, texto, causalidade, tempo e localização, conhecimento, gênero, relações, NPCs e acontecimentos autônomos.
3. Montar pacote com capítulo completo, eventos com IDs e fontes, estado novo e crônica nova, snapshot do checkpoint e manifesto SHA-256. Testar com `persistence_bridge_v44.py` e gates de QA. A revisão N+1 é candidata até publicação.
4. Gravar capítulo e eventos com nome imutável; gravar backup `checkpoint_revNNN.json` e manifesto; reler cada arquivo e validar conteúdo.
5. Atualizar estado, crônica e checkpoint correntes; reler; validar hashes internos, revisão e equivalência.
6. Atualizar **por último** `00_CONTROLE/HEAD.json` para revisão N+1, com SHA do checkpoint e lista de artefatos. Relê-lo para confirmar. Em Drive não há transação multi-arquivo/compare-and-swap nativo neste fluxo; se falha parcial ocorrer, HEAD permanece apontando para a última revisão segura e o candidato fica pendente de reparo.
7. Espelhar na Library, se o conector estiver disponível. Se isso falhar, Drive publicado continua como fonte primária e recibo indica `ESPELHO PENDENTE`.
8. Responder com o **recibo de persistência**: revisão anterior e nova, IDs de arquivo, hash, link da pasta, status de leitura de retorno, duração ficcional, lugar, decisões, vínculos, agendas e pendências; a wiki continua congelada.

## AUDITAR / RETOMAR / CHAT NOVO

O chat não é sincronizado por URL de compartilhamento: tente acessar o link, mas use HEAD e arquivos do Drive como âncora. Não existe webhook no término da conversa; o comando deve ser emitido antes de encerrar o chat e o conector precisa estar ativo. Se o conteúdo do outro chat não foi salvo/importado, não afirmar que foi visto ou registrado.

## HEAD e concorrência

HEAD não deve ser atualizado por dois chats ao mesmo tempo. Em uso simultâneo, o revisor deve detectar discrepância de base e bloquear escrita, preservando ambas as versões para conciliação. Validação de hashes reduz erros e perdas; não confere atomicidade ACID ao Drive.

## Segurança editorial

Não subir `director/*`, segredos ocultos, credenciais, dados pessoais reais do jogador ou respostas não descobertas pela narrativa para a Wiki; preferir arquivos privados. A existência de HTML no Drive não é publicação web nem URL de hospedagem funcional.
