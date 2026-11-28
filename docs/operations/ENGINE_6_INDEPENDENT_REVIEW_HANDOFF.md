# Engine 6 — entrega para avaliação independente (preparação)
Estado HOLD; este documento não é certificação, execução, conjunto reservado nem promoção.
Autoridade: docs/operations/ENGINE_6_SEMANTIC_REVIEW_PROTOCOL.md. Usar o HEAD narrativo selado e a branch de auditoria. Não executar novos capítulos. Nenhuma pergunta ou rótulo CAP023–033 é criado neste ciclo.
## Pacote do avaliador (fora do acesso do desenvolvedor até congelamento)
1. Identificar avaliador distinto e declarar conflitos. Registrar commit final imutável, HEAD, configuração de recuperação, política epistemológica, audiência, corpus e orçamento. Não tomar a configuração experimental como escolha final; requer decisão técnica depois de desenvolvimento.
2. O avaliador seleciona perguntas novas em CAP023–033, estratificadas por capítulo, domínio, dificuldade e quantidade de evidências. Registrar cobertura, dependência de casos e justificativa amostral. Incluir casos positivos, negativos, multievidência e testes de não inferência. O corpus público não é secreto; as perguntas, rótulos e decisões de adjudicação são reservados, não publicados no repositório público.
3. Registro por caso: id opaco, capítulo/linhagem, categoria, dificuldade, cursor, audiência, classificação permitida, consulta, resposta aceitável, afirmações obrigatórias/proibidas, âncoras relevantes exaustivas (path, SHA-256, offsets Unicode inicial/final), referências de contradição, critérios de aceitação e classificação crítica. Para afirmação desconhecida, documentar universo inspecionado e distinção ausência/ignorância.
4. Selar hash do pacote antes de executar. Usar corpus verificável disponível no cursor, sem restrição artificial ao capítulo-alvo; contar todas as evidências relevantes e classificar distratores. Preservar trilha do avaliador e registrar divergências e adjudicação.
5. Exportar somente métricas agregadas, denominadores, método, hash de pacote, commit e decisão enquanto o conjunto for reservado. Se o desenvolvedor receber casos/erros individuais, reclassificá-lo e preparar um novo conjunto independente antes de nova certificação.
## Relatório obrigatório
- Recuperação: recall macro/micro, precisão, MRR, k, orçamento, cobertura e intervalos de incerteza. Hit@k de uma âncora não equivale a recall exaustivo.
- Fatos, identidade, tempo, evidências, integridade crítica: numerador/denominador, erros críticos, audiência e classificação. Relações e inventário entram como estratos explícitos.
- Preferência cega e concordância autoral: avaliadores autorizados, alternativas de materiais já existentes sem história nova; não inventar aprovação.
- Desempenho: carga e máquina equivalentes, custo frio (incluindo índice) e quente, repetições, orçamento real e métricas comparáveis. Não extrapolar um piloto CAP001–011 ao uso integral.
- Recorrência: linha de base longitudinal e mesma definição de erro. Ausência de dados permanece MISSING.
## Bloqueio e próximo passo
Não publicar labels privados em branch pública. Não iniciar avaliação final sem candidato congelado e canal autorizado para o avaliador. Nenhuma autoavaliação será chamada de independente. Manter 369 testes, 9 replays e os testes semânticos acumulados. Preservar o prompt de continuidade ao final de cada relatório. A execução semântica final e a ativação dependem da evidência integral.
