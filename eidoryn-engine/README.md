> **Adendo v4.2:** correção de regressão DRAGON LORD, contrato de leitura dinâmica e auditoria editorial. Veja `CHANGELOG_V4_2.md`. Sem início de capítulo ou upload remoto.

> ATENÇÃO: A versão v4.1 é um pacote local auditado. Nenhum arquivo foi publicado no GitHub nem implantado no Supabase. O protagonista permanece sem identidade e habilidade escolhidas.

# EIDORYN ENGINE v4.2 — GitHub-ready, cloud not yet provisioned — Um mundo vivo antes do primeiro capítulo

> **Estado:** pré-produção criativa concluída como fundação local; **não publicado no GitHub**, **não implantado no Supabase** e **não conectado automaticamente a este chat**. Não há campanha iniciada: cinco habilidades continuam disponíveis, revisão 0, dia 17 de Brotar de 843 às 07:20 na Ponte de Orvald.

## O que existe neste pacote

- **306 entidades canônicas estruturadas**: base expandida das versões v2, v3 e v4 (vilas, cidades, praias, ilhas, facções, bairros e NPCs-âncora). Não são todos os habitantes de Eidoryn; novos personagens aparecem organicamente.
- **16 agendas de facção**, sem vitória automática; somente acontecimentos confirmados podem alterar o cânone.
- **Atlas visual**: continentes, região inicial e mapa urbano de Orvald; conceito artístico de fantasia original para ambientação. Mapas artísticos não substituem distâncias registradas.
- **Enciclopédia**: países, economias, clima, duas luas, marés, línguas, povos, fauna, ecologias, religiões, magia e lendas.
- **5 opções inaugurais**: METEOR, TIME STOP, DRAGON LORD, CREATION, INFINITE TREASURY. Nenhuma foi escolhida.
- **Motor SQLite local**: livro de eventos com SHA-256 encadeado, revisão concorrente, escrita atômica, replay e auditoria, memória por cena, viagem validada e contexto público separado de bastidores.
- **Gateway FastAPI privado**: geração narrativa estruturada com API OpenAI (quando configurada), transação após validação, endpoints de leitura, interface HTML responsiva e ilustração opcional de cenas salvas.
- **Migração Supabase de referência**: `sql/020_cloud_v3.sql`, não aplicada. O runtime aqui é SQLite; NÃO existe adaptador PostgreSQL de produção nesta versão.
- **60 testes locais reexecutados na v4.1**, incluindo narrativa e imagens simuladas. Não foram realizados testes de geração real na API OpenAI, de deploy remoto, de restore na nuvem ou de integração automática com ChatGPT.

## Estrutura de leitura

1. `docs/BIBLIA_DO_MUNDO_V2.md` — núcleo histórico original, com errata v3.
2. `docs/ENCICLOPEDIA_V3.md` — nova vida material do universo.
3. `docs/ENREDO_VIVO_E_DIRETRIZES.md` — 8 situações e evidências sem trilho obrigatório.
4. `docs/ERRATA_PODERES_V3.md` — cinco poderes em vigor, incluindo comando de dragões sem nerf.
5. `docs/FICHAS_CANONICAS.md` — fichas dos 16 NPCs originais; novos 12 NPCs ancorados em `data/world_extension_v3.json`.
6. `docs/ESTILO_DE_NARRACAO_E_IMAGENS.md` — linguagem narrativa e normas de ilustração.
7. `docs/ARQUITETURA_V3_E_SALVAMENTO.md` — arquitetura e segurança.
8. `docs/CRITICA_E_QUALIDADE_5W2H_V3.md` — auditoria 5W2H e critérios de lançamento.
9. `maps/` — atlas global, região inicial, bairro inicial e arte conceitual.

## Começar localmente em um PC (sem iniciar a história)

Requer Python 3.10+; a implantação online exige HTTPS, servidor com volume persistente, autenticação e custos de API.

```bash
cd eidoryn_engine_v3
python -m venv .venv
# Ativar o ambiente virtual conforme Windows/macOS/Linux
python -m pip install -r requirements.txt
python scripts/bootstrap.py
python -m unittest discover -s tests -q
```

Crie e exporte, SOMENTE NO SERVIDOR, uma chave aleatória com pelo menos 24 caracteres e `OPENAI_API_KEY`. Exemplo (shell Linux/macOS):

```bash
export EIDORYN_ACCESS_TOKEN="$(python -c 'import secrets;print(secrets.token_urlsafe(36))')"
export OPENAI_API_KEY="SUA_CHAVE_PRIVADA_DA_API"
export EIDORYN_MODEL="MODELO_COM_ACESSO_NA_SUA_CONTA"
python -m uvicorn app.server:app --host 127.0.0.1 --port 8765
```

Abra `http://127.0.0.1:8765` no mesmo computador. O servidor **não lê `.env` automaticamente**, por segurança; variáveis precisam ser exportadas ou carregadas pelo gestor de segredos do ambiente de hospedagem. Nunca inclua a chave real em arquivo versionado. Para acesso no iPhone use túnel autenticado/HTTPS e não exponha a porta sem proteção.

### Arte opcional

Para renderizar uma imagem por clique em uma cena que já foi salva:

```bash
export EIDORYN_ALLOW_IMAGE_RENDER=1
export EIDORYN_IMAGE_MODEL=gpt-image-2.5-flare
```

Essa ação gera **custo de API**; a tela sinaliza isso. Arquivos são gravados em `private_data/visual_assets` e nunca se tornam prova canônica automaticamente. Imagens reais não foram geradas pela API no teste do backend; uma arte conceitual original de referência foi incluída separadamente.

## Comandos que queremos usar

- `EIDORYN · RETOMAR` — estado do mundo, localização, últimas cenas e memórias relevantes.
- `EIDORYN · CONTINUAR` — gerar e salvar nova cena.
- `EIDORYN · ESTADO`, `EIDORYN · ATLAS`, `EIDORYN · PERSONAGENS` — consultas.
- `EIDORYN · AUDITAR` — integridade de hash e replay.

**IMPORTANTE:** esses comandos só são automáticos no aplicativo/integração que fizer as chamadas. Escrevê-los neste ChatGPT sem um backend conectado não executa rede ou salvamento por si só. Não depender do ChatGPT como única memória.

## Salvamento, mídia e retomada

O gateway chama modelo de texto e recebe uma cena com proposta de eventos estruturados. O servidor revalida tempo, local, física básica, IDs e revisão e só responde `saved:true` após commit confirmado. Se a geração ou commit falhar, responde erro e não avança o mundo. O `turn_id` permite procurar uma resposta confirmada em caso de falha de rede. É o **SQLite local** que salva; enquanto não houver deploy, este chat não acessa esses dados automaticamente.

## GitHub + Supabase (ainda a implantar)

Repositório desejado: `LucasRodrigues013/eidoryn-engine`. A conexão GitHub consultada retornou 404/nenhuma instalação com acesso; é preciso autorizar o aplicativo GitHub ao repositório para que ferramentas possam publicar nele. **Não inserir a base SQLite, `.env` ou imagens privadas no GitHub público.**

No Supabase, a conexão consultada mostrou uma organização, mas nenhum projeto. Criar um projeto exige selecionar a organização, verificar eventuais custos e implantar o esquema com testes RLS. `sql/020_cloud_v3.sql` é um desenho inicial protegido por padrão; um adaptador transacional PostgreSQL ainda precisará ser implementado e validado. Não afirmar que o banco de nuvem está pronto.

## Princípio final

Não é RPG de níveis, quests e XP. É fantasia épica participativa, com três escolhas significativas por padrão, ação livre, escala variável, cotidiano, personagens independentes e a criação de um lar ou de impérios conforme as decisões do leitor. O mundo antecede o protagonista e continua após ele.

## Expansão v4 (canon descritivo)

A expansão está em `docs/v4/` com história, atlas em camadas, Torre da Magia, povos, cotidiano, direção literária em terceira pessoa, criação de protagonista reservada ao usuário, prompt mestre e auditoria. As entidades adicionais estão em `data/v4/world_extension_v4.json`.

## Integração pendente

Consulte `DEPLOY_READINESS.md`. A conexão GitHub autenticou a conta, mas não recebeu permissão de instalação para o repositório `LucasRodrigues013/eidoryn-engine`. O Supabase confirmou uma organização e zero projetos. Portanto, não existe salvamento automático entre conversas neste momento.
