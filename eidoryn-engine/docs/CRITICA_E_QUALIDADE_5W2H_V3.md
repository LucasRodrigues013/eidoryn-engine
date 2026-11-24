# Revisão crítica v3 — 5W2H, testes e prioridades

| Dimensão | Plano com critério de aceitação |
|---|---|
| What | História vivida: mundo físico, pessoas, idiomas, comércio, religião, natureza, magia, lendas, poder e agência do leitor. Aceitar quando uma cena doméstica e uma crise imperial tiverem continuidade igualmente consistente. |
| Why | A falha histórica das conversas longas é confundir memória textual com estado verdadeiro. Solução: ledger, versões e recuperação contextual. |
| Who | Leitor decide grandes rumos, narrador produz prosa e NPCs, motor registra eventos, administrador aprova retcons; um modelo não é autoridade do banco. |
| Where | Vários continentes, ilhas, montanhas, cidades e reservas; origem Orvald. Mapa esquemático e rota conhecida independem da imagem artística. |
| When | 17 Brotar 843, 07:20 no início; 12 meses de 30 dias + cinco dias do Véu, duas luas. Dias e minutos persistidos. |
| How | Atlas/Bíblia versionados + recuperação de contexto + IA com schema estruturado + validação + commit transacional + testes automatizados. |
| How much | Código local livre, mas OpenAI API, hospedagem, armazenamento de imagens e Supabase podem ter tarifas variáveis. Antes de criar projeto pago, consultar custos. |

## Matriz editorial de riscos

| Risco | Severidade | Controle |
|---|---|---|
| Capítulo contradiz viagem | Alta | rotas plausíveis + tempo transcorrido + revisão |
| Segredo de NPC vaza ao leitor | Alta | separação entre leitura pública e diretor + teste de dados aninhados |
| Cena salva pela metade | Crítica | transação única; falha => não salva |
| História reinicia em novo chat | Alta | banco persistente acessível à interface; testes entre duas sessões |
| Protagonista vira centro de tudo | Alta | facções e eventos externos com agendas causais |
| Livro vira planilha de RPG | Alta | revisão editorial sem XP, status ou escolhas triviais |
| Universo torna-se enciclopédia morta | Alta | povoados com ofícios, instituições e tensões; cenas observáveis |
| Segredos mudam para salvar roteiro | Crítica | fatos de autor versionados e revisão explícita; unresolved identificado honestamente |
| Imagens contradizem cena | Média | ilustração não-canônica até revisão visual |
| Chave de API vazada | Crítica | segredo apenas no servidor e controle de acesso |
| Banco remoto vazio | Crítica | implantação documentada, nunca declarar online antes do teste |

## Testes de aceitação para lançamento

A) Pessoa cria cena, API confirma revisão. B) Reinicia serviço e busca cena idêntica. C) Segunda sessão recupera o mesmo hash. D) Reenvio do mesmo turn ID não duplica estado. E) Duas escritas conflitantes rejeitam uma das duas. F) Restauração de backup conserva revisões e texto. G) Segredos bloqueados para leitor. H) Viagem impossível bloqueada. I) Qualquer um dos cinco poderes começa, mas nenhum começa sozinho. J) Capítulo literário usa ritmo de cena e personagem. K) Ilustrações não alteram fatos.

**Situação atual:** testes A parcialmente cobertos localmente com narrador simulado; B/C/E e outros precisam teste em infraestrutura online para receber certificação de implantação. Nenhum deploy efetuado neste pacote.
