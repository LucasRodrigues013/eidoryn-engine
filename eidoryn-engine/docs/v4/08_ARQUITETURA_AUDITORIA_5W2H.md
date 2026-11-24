# EIDORYN v4 — Auditoria honesta e plano 5W2H

## Decisão arquitetural: não confundir camadas

**GitHub privado:** bíblia, leis, código, testes, bases estáticas, mapas de design e changelog. **PostgreSQL/Supabase:** estado mutável e cronologia por campanha, relações, turnos, conhecimento, eventos versionados, snapshots e auditoria. **Storage:** imagens originais, mapas de campanha, capas e assets com hashes. **Índice de memória:** derivado dos eventos, busca híbrida por significado e palavra com filtro de visibilidade; nunca fonte primária. **Narrador:** produz prosa e uma proposta estruturada de alterações. **Motor:** valida e confirma, só depois libera como capítulo canônico.

Não fazer commit GitHub a cada frase: causa conflito, exposição e lentidão. GitHub recebe revisões editoriais; o banco recebe turnos. Uma cena salva **somente** após confirmação do banco. Em chat normal, `EIDORYN · RETOMAR` não é automaticamente um acesso remoto nem garante gravação. A experiência consistente entre dispositivos exige app autenticado usando o mesmo backend; ChatGPT pode atuar como outra interface desde que as ferramentas estejam conectadas e autorizadas.

### Auditoria de falhas herdadas da v3 e mitigação v4

| Risco | Resultado | Melhoria |
|---|---|---|
| Locais de v3 não cobriam escala desejada | real | +80 locais concretos e +34 facções com rotina, economia e tensão |
| Fatos de diretor vazavam por contexto/semântica | risco crítico | arquivo de direção separado; só carga pública no motor da campanha |
| Facções resolvidas por salto de tempo arbitrário | risco | apenas agenda proposta, consequência confirmada em evento auditável |
| Estado técnico confundido com estado dramático | real | motor separado da prosa; testes editoriais e de integridade distintos |
| Vínculo GitHub ainda sem autorização | bloqueio confirmado no turno anterior | nenhum push/commit remoto até permissão real |
| Supabase sem projeto | bloqueio confirmado no turno anterior | migração preparada, execução exige projeto/org/custos aprovados |
| Fotos geradas mudavam geografia/roupa sem registro | risco | ficha de arte, prompt com cena e hash; imagem não determina cânone |
| V3 tem código local, não serviço online | risco | gates de produção: auth, backup de restauração, CI, teste multicliente |
| JSON de resposta garante somente estrutura | risco | validações semânticas e revisão humana para revelações e grandes mudanças |
| Mapa do planeta poderia revelar terras secretas | risco | atlas público, carta de rumor e envelopes internos segregados |

### 5W2H

| Pergunta | Resposta |
|---|---|
| **What** | Criar obra literária jogável, mundo gigantesco vivo e persistente, com descoberta, protagonismo livre e narrativa em 3ª pessoa |
| **Why** | Garantir experiência contínua de leitura e participação sem contradições ou menus repetitivos |
| **Where** | Conteúdo no GitHub; estado no banco privado; imagens no storage; interface web/celular e sessão autorizada do ChatGPT |
| **When** | Antes do Capítulo 1: validação literária, autorização do repo, cloud, backup, teste cruzado e seleção inicial |
| **Who** | Autor/leitor decide protagonista e destinos; IA narra; motor e editor verificam; NPCs possuem agência própria |
| **How** | Cena prosa+eventos JSON; verificação; commit atômico; leitura pós-commit; memória recuperada por relevância, cronologia e proveniência |
| **How much** | Protótipo local não tem custo de infraestrutura externa; hospedagem, texto e imagens demandam orçamento e cotas a validar antes de ativar |

### Portões para início da campanha (nenhum alegado como cumprido remotamente)

- [x] Bíblia de época, cultura, reinos, leis e calendário criados
- [x] Ficha protagonista pré-preparada; poder não escolhido
- [x] Atlas público e envelopes de não-cartografado separados
- [x] Registro local transacional/imutável da linha canônica
- [x] Revisão editorial em terceira pessoa e cena de demonstração não-canônica
- [ ] GitHub autorizado para `LucasRodrigues013/eidoryn-engine` e arquivos publicados em commit SHA verificado
- [ ] Supabase: projeto criado, DDL migrado, RLS e leitura segura testados
- [ ] App hospedado em HTTPS, autenticação, rate limit, custos e backup testados
- [ ] Ensaio real de 100 turnos incluindo restauração de backup e troca de dispositivo
- [ ] Protagonista e poder inaugural escolhidos e registrados

### Critérios mínimos de qualidade do livro

Em 20 cenas de ensaio independentes, buscar: 0 violação dura de cânone, 0 vazamento de direção, 0 avanço sem commit, 0 escolha já decidida sem leitor, 0 viagem impossível, e no máximo 1 falha editorial menor por cinco cenas após revisão. Subjetividade de prosa exige leitor humano; testes unitários não provam beleza literária.

### Fontes metodológicas

- Brandon Sanderson, Laws of Magic: compreensão da magia e limites conhecidos; expandir sistemas antes de inventar novos.
- Justin Alexander, scenario/node design e Three Clue Rule: situações abertas e várias pistas independentes.
- Blades in the Dark, progress/faction clocks: agendas de organizações fora da cena, adaptadas sem XP ou rolagem pública.
- OpenAI Responses API, structured outputs / function calling / conversation state: separar prosa do evento estruturado e integrar ferramentas.
- Supabase docs de RLS e Data API: autorização por usuário, segredo somente no servidor, testes de políticas.

A inspiração é de técnicas, não uma cópia de cenários ou personagens protegidos.
