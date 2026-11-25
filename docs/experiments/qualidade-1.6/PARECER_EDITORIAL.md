# Parecer editorial — homologação experimental 1.6
Status: experimento NÃO CANÔNICO. Base oficial 6469b6fd417447ca8a14c7c50a5a2fd5aae1fad2; HEAD f7b2dd88efb26faf045cf12b8d991444ecaf2595a408a39cb40d077f8b75d8c2. Nenhuma escolha real ou alteração em main.
## Resultados medidos
Rota A: 3 capítulos, 5.841 palavras narrativas; dia 8 parcial 757, dia 9 completo 5.016 em dois capítulos iniciados, dia 10 parcial 68; intervalo 42h05. Rota B: 537 palavras, 1 capítulo, decisão material após 1h45. Total 6.378. Nenhum parágrafo longo duplicado e nenhum alerta legado; A25/B25 recebem aviso consultivo de capítulo breve. Teste de uma jornada completa, não homologação de três dias. Referência: RESULTADO_TECNICO.json, execução 45601390549. 22 verificações positivas; 11/21 mutações bloqueadas; 10 aceitas indevidamente. Os testes de mutação chamam validate_submission, não persistem dados.
## Leitura editorial própria (não avaliação independente)
Mesma matriz da auditoria anterior: ritmo 9,1 (25%); progresso 8,5 (20%); imersão 8,9 (15%); personagens/diálogos 8,8 (10%); recompensa 8,8 (10%); agência 9,5 (10%); continuidade literária 9,2 (10%). Média 8,94/10. Nota da prosa experimental, não da segurança. Pontos fortes: diálogo de Barek/Edria com objetivo de trabalho; música recupera Tessa/Malvi/Soren/Maela sem novo encontro; arco carta e chave cria ligação com Orvald; inscrição e narrativa de Ilva oferecem profundidade histórica sem atribuir solução à Sexta Lei; Remo parte por iniciativa local; opção B não pune recusa. Melhorias: cortar explicações negativas repetidas sobre regras/consentimento que soam como relatório, substituir por ações e subtexto; não fazer da visita local uma sequência de professores; contraste emocional maior, um acontecimento de escala mais ampla quando causal; título A25 da cena final menciona rumor sem rumor; A27 menciona tarde combinada quando apresentação era à noite; despesas novas pouco quantificadas, registrar os valores quando a cena os fixa, não reconstruir saldo antigo; a trama mítica só foi evocada, não teve avanço substantivo. Combate, travessia longa, consequências de recusa após vários dias e pesquisa histórica prolongada não exercitados; B apenas 1h45. Não afirmar qualidade geral >9.
## Riscos descobertos (bloqueio necessário em evolução posterior)
- Inventário corrente esvaziado mantendo hash base
- Saldo fictício exato
- Espadas/equipamento preferido removidos
- Teurgia dominada sem foco
- Locais visitados apagados
- Eventos antigos apagados
- Pendências operacionais apagadas
- NPC mantém nome mas troca identidade
- Revisão vazia de conteúdo, mas campos não vazios
- Nerf explicitamente assinalado e autoatestação
O teste de autorização modificada bloqueou por divergência do literal de continuação; não autentica mensagem de plataforma. Evidência semântica real é indispensável.
## Recomendação, não ativada: 1.6.1 — Continuidade forte e mundo vivo
1. Índice unificado de pessoas, locais, inventário e fontes (checkpoint + recuperação + estado recente), IDs estáveis, alias, fato/relato/inferência/ramo incompatível. Detectar duplicidade, jamais apagar.
2. Eventos e locais cumulativos protegidos; alterações justificadas por deltas explícitos, com fonte de cena, antes/depois e motivo; preservar atributos de NPC, poderes, itens/custódia e pendências; distinguir estado atual e registros históricos superados. Registros quantitativos conhecidos, unidade, origem; saldo desconhecido permanece desconhecido. Mudanças econômicas justificadas, sem inventar disponibilidade.
3. QA semântica: bloquear nerf conhecido em vez de aceitar simples revisão; não tratar declaração do narrador como prova, não garantir autenticação de escolha ou nota. Revisão evidenciada com trechos/contraprovas. Repetir casos adversariais e criar casos de falsos positivos legítimos.
4. Tramas em camadas: horizonte mítico Sexta Lei (sem solução ou profecia pré-escrita), processos históricos de mundo, arcos regionais, objetivos escolhidos, relações/cotidiano. Relógios causais de NPC/facção com condição de avanço, fonte, alcance e visibilidade; nunca confundir ocorrência do mundo com conhecimento de Elion. NPCs resolvem/agravam questões sem ele. Oportunidades aparecem via testemunhos, cartas, encontros e tradições conforme plausibilidade; não convergir todas as rotas para missão obrigatória. Registrar progresso, manutenção, recompensa e consequências; não quota de avanço de todos os fios por dia.
5. Retorno de longo prazo: acompanhar três dias reais completos e exercícios adicionais isolados (combate, viagem, recusa prolongada, reencontro em Orvald); comparar densidade, qualidade, autonomia e regressões. Separar nota literária, verificações estruturais e auditoria adversarial.
Sem alterações propostas em main nesta auditoria. Estado oficial continua cap024, 24 Brotar 843 12h30, Três Moinhos.
