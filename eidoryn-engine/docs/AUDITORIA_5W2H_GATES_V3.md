# Auditoria editorial e técnica — EIDORYN v3

## 5W2H

| Pergunta | Resultado verificável |
|---|---|
| **What — O quê?** | Universo de fantasia épica original, com literatura interativa e estado persistente; não RPG numérico. |
| **Why — Por quê?** | Lembrar consequências, permitir vivência longa, preservar poder e autonomia de sociedades. |
| **Who — Quem?** | Leitor escolhe atos transformadores; IA narra; NPCs agem por objetivos; motor valida; editor versiona o cânone. |
| **Where — Onde?** | Começa na Ponte de Orvald; Ildara, Névora, Talassar e terras ainda não conhecidas; código no GitHub quando autorizado, estado no banco. |
| **When — Quando?** | PRE_GAME até escolha explícita, ano 843 17 Brotar 07:20; sem saltos não narrados. |
| **How — Como?** | Seed versionado, ledger append-only, testes, recuperador contextual, abertura com cinco opções, API local com commit antes de exibir. |
| **How much — Quanto?** | Código local gratuito; infraestrutura e modelos externos dependem de consumo e plano, sempre com controle de custo. |

## O que NÃO devemos fazer

- Criar 1.000 NPCs vazios: prioridade em instituições, famílias e personagens que entram em cena.
- Resolver todos os grandes mistérios antes da primeira pista: hipóteses são versionadas e soluções exigem teste editorial e evidência.
- Engessar escolhas do jogador em menus: três sugestões quando úteis, sempre ação livre.
- Imunizar adversários quando o protagonista usar o poder OP com criatividade.
- Transformar toda hora em capítulo, nem saltar dias sem pessoas vivendo entre os fatos.
- Transformar imagens em provas de realidade: texto confirmado e ledger vencem a imagem.
- Publicar cenas que o modelo gerou sem confirmar salvamento; não afirmar sincronização quando existe só protótipo.

## Gates

| Gate | Critério | Situação atual |
|---|---|---|
| G0 - cânone | IDs únicos, cinco poderes, passado e clima coerentes | **Local aprovado** |
| G1 - estado | idempotência, replay, horário, escolha não retroativa, localização | **Testes locais aprovados** |
| G2 - narrativa | dez cenas de avaliação humana: voz, tempo, cotidiano, estilo, agência, romance e ação | **Pendente** |
| G3 - conectividade | GitHub autorizado e teste de commit/leitura | **Bloqueado por permissão** |
| G4 - banco online | RLS, transação, backup/restauração, escopos de acesso | **Pendente** |
| G5 - produção | dois dispositivos e retorno automático com 100+ turnos de estresse | **Pendente** |

## Stress test literário

Cenas de prova: (1) café em Orvald sem intriga; (2) negociação com rainha que não conhece o protagonista; (3) uso devastador de METEOR sem nerf; (4) TIME STOP sem confundir relógio social; (5) conversa com dragão livre; (6) construção de água quente com CREATION e impacto civil; (7) origem de tesouro sem inflação aleatória; (8) meses de viagem com personalidade preservada; (9) retorno a uma vila após anos; (10) romance consensual que sobreviva a divergência legítima. Ler como literatura, não como relatório de IA.

## Fontes externas de metodologia

- Brandon Sanderson, *Sanderson's Laws of Magic*: https://faq.brandonsanderson.com/knowledge-base/what-are-sandersons-laws-of-magic/ — magia deve ser compreensível e suas limitações significativas.
- The Alexandrian, *Node-Based Campaigns*: https://thealexandrian.net/wordpress/45268/roleplaying-games/the-secret-life-of-nodes-part-2-node-based-campaigns — preparar situações e múltiplas pistas, não roteiro inevitável.
- Blades in the Dark, *Progress Clocks*: https://bladesinthedark.com/progress-clocks — projetos de facções continuam fora da cena.
- Inkle, *Ink*: https://www.inklestudios.com/ink/ — ramificação e variáveis de narrativa, sem perder texto literário.
- OpenAI, *Structured Outputs*: https://developers.openai.com/api/docs/guides/structured-outputs — gerar saída estruturada antes de validar persistência.
- GitHub, *Secure use*: https://docs.github.com/en/actions/reference/security/secure-use — limitar credenciais e privilégios.
- Supabase, *RLS*: https://supabase.com/docs/guides/database/postgres/row-level-security — restringir acesso por proprietário.

São metodologias e documentação técnica; a história, regiões, personagens, nomes e conteúdo de Eidoryn são originais.
