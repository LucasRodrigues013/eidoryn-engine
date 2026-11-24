# Auditoria crítica e 5W2H — EIDORYN v2.0

## Diagnóstico
V1 resolvia parcialmente o problema de persistir um cânone: tinha um seed, registros e diretrizes. Mas ainda tratava o universo como coleção de entidades e a experiência como roleplay. V2 muda o objetivo: **ficção interativa de longa duração com continuidade verificável, sem mecânica de RPG aparente**.

## 5W2H

| Dimensão | Resposta verificável |
|---|---|
| **What — O quê?** | Uma história de fantasia isekai em mundo contínuo, com atlas, cronologia, poderes, líderes, conflitos e consequências reais. |
| **Why — Por quê?** | Permitir imersão e autoria compartilhada por anos sem esquecer personagens, invalidar escolhas ou resetar poderes. |
| **Who — Quem?** | Leitor decide escolhas significativas; narrador interpreta o mundo; motor valida estado; personagens e facções operam com autonomia. |
| **Where — Onde?** | Começa na Ponte de Orvald; expande-se a Ildara, Névora, Talassar e territórios desconhecidos, sem trilho obrigatório. |
| **When — Quando?** | Pré-jogo agora; início proposto em 17 de Brotar, ano 843, 07:20, primavera. Calendário e eventos sincronizados. |
| **How — Como?** | Bíblia e atlas versionados + ledger append-only + fatos/rumores separados + validação + recuperação contextual + IA narradora. |
| **How much — Quanto?** | Custo local de biblioteca Python/SQLite: zero de serviço. PostgreSQL, armazenamento, hospedagem e consumo de modelos poderão gerar custos variáveis; medir antes de implantar. |

## Perguntas difíceis e respostas

**Estamos construindo magia antes das pessoas?** Não. Cada poder deve causar situações humanas, culturas, riscos compreensíveis e fascínio; não existe tabela de dano como objetivo.

**A cronologia realmente funciona?** Ano civil de 365 dias; relógio armazena dia absoluto e minuto. Testar ano, mudança de mês, Dias do Véu, estação e monotonicidade.

**O mapa realmente serve para viajar?** Posições e relações precisam ser canônicas; estimativas de distância por estrada e mar dependem de escala/condições. Dois mapas ilustram localização; banco guarda origem, destino e duração para cada deslocamento confirmado.

**Precisamos de mil NPCs antes da história?** Não. Precisamos de instituições, governantes, sociedades, locais, tensões e alguns personagens vívidos. Novo NPC deve surgir com memória e ser registrado quando tiver importância.

**O Sistema narrador sabe todos os mistérios?** Não. Regras operacionais do Sistema são distintas de conhecimento cosmológico, e segredos não aparecem no texto nem no resumo público.

**O mundo muda sem o protagonista?** Sim, mas só quando o tempo narrativo decorre e há causas plausíveis. As facções não ganham objetivos automaticamente com um contador cego de dias; o motor registra progressos motivados por eventos.

**A escolha altera de verdade a história?** Sim: escolhas têm efeitos no estado e nas relações. Não oferecer alternativas falsas que terminam no mesmo resultado essencial.

**Isso já sincroniza com qualquer ChatGPT?** Não. O pacote local é funcional; uso fluido entre chats requer banco hospedado, autenticação, integração de ferramentas, permissões e rotina de gravação. Um comando sem integração não tem acesso mágico ao banco.

**Como evitar retcon involuntário?** Seed versionado, ledger com hash encadeado, replay de projeções, revisão esperada e alteração intencional em branches/editorial.

**Como evitar desperdício de contexto?** Buscar por local, pessoa, linha temporal, relevância, fonte e permissões. Não enviar enciclopédia inteira para toda resposta.

**Como evitar anotações chatas?** O texto é literatura; ledger, auditoria e resumo ficam invisíveis ao leitor, a menos que ele peça ver estado ou atlas.

## Portões de qualidade antes do Livro I

1. [x] Identidade narrativa não-RPG definida.
2. [x] Cinco habilidades inaugurais preservadas como escolhas possíveis.
3. [x] Calendário, estações e referência de hora projetados.
4. [x] História, geografia, reinos, líderes, fauna e cosmologia-base escritos.
5. [x] Fichas de âncoras centrais, não população inteira.
6. [x] Contrato de escolhas livres e narração orgânica.
7. [x] Seed local com entidades e conflitos independentes.
8. [x] Validação programática de calendário e integridade, sujeita à execução dos testes.
9. [ ] Ensaio literário de consistência aprovado pelo leitor.
10. [ ] Banco online provisionado e regras de acesso testadas.
11. [ ] Integração com a interface escolhida e teste entre duas sessões concluído.
12. [ ] Publicação de versão estável, backup externo e plano de recuperação.

## Riscos remanescentes
**Críticos:** ausência de hospedagem/sincronização; vazamento de segredos do narrador por consultas mal filtradas; histórias gravadas parcialmente; conflitos de escrita concorrente. **Altos:** deriva de personalidade em longos arcos, inconsistência de distâncias e escalas, mistura de boatos com fatos, inflação de novos poderes. **Moderados:** excesso de lore antes de interação e disparidade de estilo entre modelos.

## Decisões de produto
- Um narrador literário, não uma interface de videogame.
- Universo original referenciado em isekai e fantasia épica, sem reutilizar enredos e personagens protegidos.
- História indefinida e autônoma; não roteiro linear pré-gravado.
- Poderes iniciais iguais em fantasia central às cinco opções do painel referencial.
- Narrar primeiro com consistência; conferir e gravar em seguida, mas NÃO liberar uma cena como canônica sem persistência confirmada.
- Quando a integração externa falhar, sinalizar rascunho não salvo e oferecer exportação local.

## Base externa consultada
Brandon Sanderson, *Laws of Magic* (https://faq.brandonsanderson.com/knowledge-base/what-are-sandersons-laws-of-magic/) — clareza e profundidade na magia. The Alexandrian, *Don't Prep Plots* e *Three Clue Rule* (https://thealexandrian.net/wordpress/4147/roleplaying-games/dont-prep-plots; https://thealexandrian.net/wordpress/1118/roleplaying-games/three-clue-rule) — preparar situações e múltiplas pistas. Blades in the Dark, *Progress Clocks* (https://bladesinthedark.com/progress-clocks) — facções com agendas no tempo. Inworld, *Long-term memory* (https://docs.inworld.ai/realtime/usage/long-term-memory) — capturar, persistir e recuperar memória entre sessões. OpenAI, *Function calling* e *MCP* (https://developers.openai.com/api/docs/guides/function-calling; https://developers.openai.com/api/docs/guides/tools-connectors-mcp) — integração de ferramentas ao sistema externo.
