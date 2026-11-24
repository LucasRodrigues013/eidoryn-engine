# Arquitetura de memória, conexão e publicação — EIDORYN v3

## A separação que impede o colapso de memória

**GitHub privado:** documentação, fichas-base, migrações, diagramas, código, prompts normativos, testes e mudanças revisadas. **Banco transacional:** sessões, turnos, prosa integral, estado mutável, localização, relógios de facção, relações, inventários e conhecimentos. **Armazenamento de mídia:** imagens, versões de ilustrações, mapas e outros objetos grandes. **Índice semântico:** pesquisa derivada, nunca fonte primária, com documento, chunk, nível de acesso, revisão e hash. **Interface:** app local/online ou ChatGPT com integração explícita.

Uma alteração do cânone deve ser comunicada em dois níveis: evento do mundo (o que realmente aconteceu) e edição de documentação (o que a bíblia aprendeu). GitHub não é substituto de banco: commit a cada geração cria conflito, custo operacional, exposição de segredos e leitura lenta.

## Protocolo de um turno

1. Cliente envia mensagem e ID idempotente.
2. API verifica sessão, identidade, revisão e hash; obtém data/local, poder, últimas cenas e fragmentos relevantes.
3. IA gera prosa + JSON estrutural de eventos + opções + prompt visual opcional.
4. Motor valida contra regras de identidade, calendário, causalidade, sigilo, geografia, habilidades e estado.
5. Transação serializável/otimista grava cena + eventos. Em caso de falha, nada fica confirmado; usuário recebe erro e pode solicitar revisão.
6. A resposta retorna com `saved=true`, `revision`, `turn_id` e hash da cadeia, somente após commit.
7. Worker opcional gera imagem e grava metadados; outra rotina atualiza índice semântico e checkpoint. Falha de imagem ou vetor não afeta o cânone já salvo.

O runner local (`engine/runner.py`) implementa os passos 2–6 em SQLite, mediante configuração de modelo e chave. A interface web local (`app/index.html`) chama esse runner pela API FastAPI. Nenhum componente remoto foi provisionado.

## Banco remoto — desenho de implantação

- PostgreSQL como fonte única de verdade e `world_id`+`session_id` como escopo de cada tabela.
- RLS com políticas por proprietário e divisão de campos `public/player/director`, assegurada também no backend. Dados de diretor NUNCA enviados diretamente a navegador.
- `turns` com `UNIQUE(world_id,turn_id)`, `expected_revision`, bloqueio da linha de `worlds` e gravação atômica de eventos.
- `events` append-only com hash da carga e predecessor; snapshots periódicos a cada 20–50 turnos para acelerar retomada.
- Índice híbrido (palavras-chave + embeddings) limitado por escopo/visibilidade; fontes trazem `revision` e `source_event`.
- `media_assets` com hash, prompt, modelo, visibilidade, personagens representados e chave de storage.
- Backup automático com teste de RESTAURAÇÃO, retenção definida e exportação para arquivo portátil a pedido.
- Migrações idempotentes e gates de CI antes de deploy; ambientes `staging` e `production` separados.

Há um desenho SQL inicial no arquivo `sql/010_backend_postgres_design.sql`, **não aplicado em projeto remoto e não revisado como migração pronta para produção**.

## Conexão GitHub neste atendimento

O repositório informado é `LucasRodrigues013/eidoryn-engine`. A conta GitHub autenticada foi `LucasRodrigues013`, mas o repositório retornou HTTP 404 ao conector, que não listou instalações/repositórios acessíveis. É necessário autorizar especificamente esse repositório nas configurações de GitHub do ChatGPT. Não afirmar publicação remota até receber commit SHA de confirmação.

Passos seguros após a autorização: confirmar visibilidade privada; ler README e branch inicial; comparar com pacote v3; publicar em branch de revisão; executar testes; abrir pull request; revisar; integrar na branch principal; criar projeto Supabase e aplicar migrações após validação separada. Nunca colocar `.env`, chave OpenAI, senha de banco ou segredo de narrador no GitHub.

## Limite da integração com ChatGPT

O comando `EIDORYN · RETOMAR` pode ser tratado por um chat com ferramentas autorizadas, mas uma conversa comum não garante execução de ações de gravação em cada mensagem. Para garantia técnica de salvamento a cada geração é necessário que a geração PASSE pela aplicação/backend e só seja exibida depois do commit, exatamente como protótipo local implementa. Uma integração MCP com leitura/escrita e política de ferramentas pode complementar a experiência, com disponibilidade variando conforme conta/plano.

## Plano de implantação profissional

1. Autorizar GitHub e publicar fonte v3 sem segredos, com CI funcionando.
2. Criar projeto Supabase privado e ambiente de teste; ajustar esquema, índices, RLS, API server-side e migração.
3. Fazer ensaio de 100 turnos: início, viagens, choques de revision, segredos, retcon em branch, restauração de backup e trocas de dispositivo.
4. Habilitar gateway seguro com autenticação e rate limit; deploy HTTPS; testes com dois dispositivos.
5. Abrir primeira escolha só após ciclo de leitura+escrita+recuperação em outra sessão aprovada.

## Custos

O protótipo local de ledger não requer serviço pago. Chamadas de texto, geração de imagem, armazenamento, banco e hospedagem poderão gerar custos. Evitar prometer valores sem consultar cota e consumo reais. Defina limites diários e monitoramento antes de ativar arte recorrente.
