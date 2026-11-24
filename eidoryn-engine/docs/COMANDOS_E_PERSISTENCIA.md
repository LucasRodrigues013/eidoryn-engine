# EIDORYN — Comandos de retomada e arquitetura futura

## Experiência desejada

> **EIDORYN · RETOMAR**

**Quando o backend estiver conectado**, esse comando de linguagem natural deverá acionar um fluxo: identificar usuário e campanha autorizada, carregar revisão e hash, consultar calendário/local, recuperar cena e personagens relevantes, checar eventos pendentes, montar um contexto curto com fontes e abrir uma nova cena. Ao terminar, converter acontecimentos aceitos em eventos, validar e salvar em uma única transação com confirmação. Só depois um turno passa a ser canônico.

Outros comandos conversacionais: `EIDORYN · ESTADO` (resumo diegético do momento), `EIDORYN · ATLAS` (mapa/região e viagens), `EIDORYN · PERSONAGENS` (pessoas conhecidas e relações observáveis), `EIDORYN · CRONOLOGIA` (tempo e marcos confirmados), `EIDORYN · EXPORTAR` (cópia versionada). Comandos não aparecem toda vez no texto literário.

**Sem conexão externa**, esses nomes são apenas comandos interpretados na conversa. Não existe integração automática implícita entre chats. Para retomar sem integração, fornecer o último arquivo de estado ou pacote de exportação.

## Camadas do projeto

1. **World Bible** (`docs/`): geografia, história, regras e opções de poder. Versionada e auditada editorialmente.
2. **World seed** (`data/world_seed_v2.json`): fichas iniciais, organizações, leis, lugares e poderes com IDs estáveis.
3. **Worldpack** (`data/worldpack_v2.json`): entidades adicionais, relógios contextuais, calendário, interseções e culturas.
4. **Mapa estruturado** (`data/cartography_v2.json`): topologia conhecida e rotas.
5. **Ledger transacional** (`engine/chronicle.py`): SQLite local com hash de eventos, revisão e replay das projeções.
6. **Camada narrativa** (contrato de escrita): seleção de contexto, observação do protagonista, interpretação de NPCs e prosa.
7. **Ponte remota (FUTURA)**: PostgreSQL/Supabase, API/autenticação, funções permitidas, teste ponta a ponta em dois chats/dispositivos.

## Loop operacional na integração

```
COMANDO → autenticar campanha → GET state/scene/context
→ motor seleciona memórias pertinentes e filtra segredos
→ modelo escreve cena literária → candidato a evento estruturado
→ checar efeitos, origem, autor, dia/hora, causalidade e revision esperada
→ COMMIT atômico + hash + idempotência
→ liberar cena como cânone; em falha, marcar UNSAVED_DRAFT
```

**Conflitos concorrentes:** se dois chats tentarem gravar sobre a mesma revisão, um deles deve ser recusado, reler o estado e só prosseguir após resolução; não duplicar eventos nem sobrescrever a campanha.

## Política de privacidade e segurança

O modelo não recebe segredos de outras campanhas. Diferenciar dados do leitor, segredos do narrador, crenças de NPCs e fatos públicos. A camada online precisa de autenticação por usuário e Row Level Security para leituras; escrita direta do cliente aos eventos não deve ser permitida. Chaves de serviço somente no servidor. Nunca expor endpoints administrativos ou banco SQLite em uma URL pública sem acesso autenticado.

## Estado atual do pacote

**Implementado:** seed estruturado, cronologia/calendário, base SQLite local, motor de eventos, audit_pack, hash, consulta pública/diretor, mapas e fichas. **Não implementado:** hospedagem, autenticação Supabase real, servidor MCP, leitura/gravação automática pelo ChatGPT, processamento automático de texto em eventos pela IA, multidevice em produção. Os contratos de SQL são uma especificação para implantação, não uma prova de deploy.

## Próximos marcos de implantação

A — aprovar bíblia e contrato narrativo; B — provisionar repositório GitHub privado; C — criar projeto Supabase e aplicar migrations em ambiente isolado; D — criar serviço API com endpoints autorizados `resume`, `context`, `propose`, `commit`, `export`; E — conectar via ferramentas suportadas; F — testar duas sessões concorrentes, segredos, falhas de escrita, backup e restauração; G — só então iniciar Livro I.

## WORLD PULSE — vida sugerida entre cenas

`python engine/worldpulse.py --db eidoryn_v2.sqlite3 --location loc_passagem` recupera data, estação, região e possíveis atividades de habitantes e facções. A saída é **uma proposta literária determinística** para enriquecer a cena; ela não altera o banco nem declara que rumores ocorreram. O motor de gravação continua sendo a única autoridade para transformar essas propostas em eventos canônicos. A autonomia de personagens requer causalidade e agenda; não equivale a acontecimentos inventados em background enquanto o sistema está desligado.
