# Engenharia de continuidade e salvamento — EIDORYN v3

## Separar ficção, memória e código

1. **Atlas canônico e Bíblia**: JSON/Markdown e mapas versionados em Git. Apenas fatos da pré-produção; novas descobertas aprovadas por revisão.
2. **Estado mutável**: SQLite para protótipo e PostgreSQL futuro; fatos de campanha imutáveis por evento com hash encadeado e revisão esperada.
3. **Recuperação em camadas**: últimas cenas + local atual + personagens presentes + fatos pertinentes + lembranças antigas buscadas + calendário. Um resumo não substitui o registro de cenas.
4. **Cérebro literário**: modelo cria texto e PROPOSTA de eventos, não edita banco diretamente.
5. **Motor confiável**: verifica autorização, datas, local, existência, viagens, eventos e concorrência. O commit é uma transação. Só depois a resposta recebe `saved:true`.
6. **Ilustração**: prompt de imagem marcado `PROMPT_ONLY`; renderização paga opcional é solicitada à API de imagem por clique, e somente um PNG validado e armazenado é chamado `rendered`. A imagem continua interpretação artística, não prova de cânone.
7. **Controle de mudanças**: Git para documentos e dados estáticos; banco para turnos e estado. Não usar Git como transação de cada capítulo nem Supabase como substituto da Bíblia.

## Fluxo real de salvamento

```
Leitor -> gateway autenticado -> estado revision N -> contexto pesquisado
       -> modelo gera cena + eventos estruturados
       -> validação de conteúdo e física/tempo/identidade
       -> commit SQLite transacional esperado revision N
       -> resposta com revision N+1 + hash + cena + escolhas
```

Se o processo falhar entre escrever no banco e o navegador receber o resultado, o cliente usa `GET /v1/turns/{turn_id}` para consultar a existência do turno. Não repetir geração com o mesmo ID esperando que o modelo retorne exatamente o mesmo texto. O gateway só tem garantias de transação em SQLite local; em produção precisa implantar o protocolo equivalente com bloqueio por mundo no PostgreSQL (`SELECT ... FOR UPDATE`), idempotência persistida e índice de revisão. Integração remota não foi realizada.

## Segurança obrigatória

- Chaves `OPENAI_API_KEY`, `EIDORYN_ACCESS_TOKEN` e futuras chaves Supabase sempre no servidor, nunca no GitHub ou HTML público. `.gitignore` exclui segredos e bancos.
- App requer `Authorization: Bearer ...` até em leituras de estado; interface guarda segredo somente na memória da aba, não em localStorage.
- Não hospedar o gateway com SQLite em arquivo efêmero; usar volume permanente ou migrar PostgreSQL.
- Gateway de demonstração serve uma única campanha. Para múltiplos jogadores exigir login por usuário, limite de acesso, RLS e escopo por `world_id`.
- Eventos de diretor/segredos jamais podem ser retornados no endpoint de contexto do jogador.
- Não criar repositório público para guardar cenas privadas, segredo narrativo ou dados pessoais.
- Testar restore de backup e isolamento de mundo antes de convidar outros usuários.

## Comandos da aplicação

- `EIDORYN · RETOMAR` → buscar `revision`, data, local, últimos capítulos e caminhos abertos; narrar sem nova inicialização.
- `EIDORYN · CONTINUAR` → geração de turno seguida de validação e gravação; nova resposta não é marcada salva antes do commit.
- `EIDORYN · ESTADO`, `EIDORYN · ATLAS`, `EIDORYN · PERSONAGENS` → apenas leitura contextual.
- `EIDORYN · AUDITAR` → verificar hashes, revisão e consistência de estado.

Esses comandos são protocolo projetado; **não são comandos nativos ativados no chat atual**. Em uma aplicação ou integração que implemente as rotas, podem operar automaticamente.

## Supabase

Nenhum projeto Supabase existia na conexão na data da consulta. `sql/020_cloud_v3.sql` é **proposta não aplicada**. Para implantar: criar projeto após verificar custo, rodar migrations revisadas em ambiente de teste, implementar transação equivalente ao SQLite, criar autenticação e RLS, fazer teste de leituras negadas, restaurar backup e integrar o gateway. Não supor que o SQL sozinho é um servidor funcional.
