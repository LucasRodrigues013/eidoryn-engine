# Avaliação de prontidão ponderada — RC1 versus RC2

Protocolo operacional desta rodada (não escala validada cientificamente). Quatro critérios de igual peso dentro de cada dimensão: 1 = evidência funcional suficiente para o critério estreito; 0,5 = parcial/estrutural; 0 = ausente ou não verificado. Peso da dimensão × soma/4. Aplicar a ambos os códigos com os mesmos critérios e evidências. A matriz é avaliação provisória do mesmo assistente, não nota de literatura ou satisfação. Não compensar gates críticos: produção bloqueada por migração e autenticação/recuperação de escolha real, integração externa e leitura autoral. Meta 90 não cumprida.

| Dimensão (peso) | Critérios 1–4 | RC1 | RC2 | Evidência |
|---|---|---|---|---|
| Worldbuilding (12) | atlas preservado; público sem campos privados; causalidade de estoques e rotas; simulação ampla de civilizações | 1/.5/.5/0 | 1/1/.5/0 | manifesto, reserved_context, economia/rotas sintéticas, lacunas atlas |
| Character building (12) | identidade/perfil; objetivos/vozes com evidências; teste de diferenciação; emoções e relações justificadas | 1/.5/0/.5 | 1/.5/.5/.5 | 13 dossiês, RC1 04/05/10, voice_probe; não avalia vozes humanas |
| Narrativa/imersão (15) | contrato literário; direção seletiva contextual; revisão comparativa com amostras; narrador real integrado | 1/.5/0/0 | 1/1/.5/0 | políticas, direction, amostras abaixo, integração pendente |
| Cânone/continuidade (15) | hashes e preservação; transações; paridade de calendário; migração e separação de rascunhos | 1/1/0/.5 | 1/1/1/.5 | recovery, rollback, calendar_epoch, migração oficial bloqueada |
| Memória/persistência (12) | replay; backup; integridade de recuperação seletiva; retomada em conversa e persistência oficial | 1/1/.5/0 | 1/1/1/0 | audit, backup, hot/cold tamper; produção pendente |
| Agência/consequências (10) | 3 escolhas+livre; origem autoral verificável; efeitos divergentes vividos; direção que não impõe trama | 1/.5/.5/.5 | 1/.5/.5/1 | RC1 options/choice, direction, operador confiável sem autenticação |
| Poderes/progressão (8) | cinco definições preservadas; contrato estrutural anti-nerf; revisão de prosa; combate/progressão completos | 1/1/.5/0 | 1/1/.5/0 | contrato, test_11, teste Dragon e alertas; sem validação semântica abrangente |
| Autonomia mundo (6) | agendas por tempo ficcional; dependências/recursos; propagação; escala de simulação variada | 1/0/0/.5 | 1/1/.5/.5 | benchmarks, unfunded, news_travel; escala sintética simples |
| Design/experiência (5) | identidade/UX documentadas; experiência jogável integrada; satisfação medida; direção e escolha não intrusivas | 1/.5/0/.5 | 1/.5/0/1 | contrato v4.6, direct; sessão real pendente |
| Engenharia/desempenho (5) | regressões locais; conexões corrigidas no ativo; dependências reduzidas; CI externa | 1/0/1/0 | 1/.5/1/0 | 44→61, patch testado mas não aplicado ao ativo, stdlib, sem CI |

| Pontos | RC1 | RC2 |
|---|---:|---:|
| Worldbuilding | 6.000 | 7.500 |
| Character building | 6.000 | 7.500 |
| Narrativa/imersão | 5.625 | 9.375 |
| Cânone/continuidade | 9.375 | 13.125 |
| Memória/persistência | 7.500 | 9.000 |
| Agência/consequências | 6.250 | 7.500 |
| Poderes/progressão | 5.000 | 5.000 |
| Autonomia | 2.250 | 4.500 |
| Design/experiência | 2.500 | 3.125 |
| Engenharia | 2.500 | 3.125 |
| **Total provisório** | **53.000** | **69.750** |

O delta +16,75 é mudança de cobertura/prontidão nesta rubrica escolhida; não medida causal de melhoria literária nem nota de publicação. Os critérios de produção continuam bloqueantes. O teto de 90 é meta, não resultado.

## Amostras A/B — laboratório literário, não cânone

Brief idêntico: um viajante sem nome e sem ação decisiva atribuída, ponte danificada pela cheia, uma artesã quer reparar a estrutura, um barqueiro quer manter o sustento. As marcas de uma pedra antiga sugerem possibilidade de investigação, mas origem é desconhecida. Terceira pessoa próxima. Três alternativas materialmente diferentes mais ação livre. Ambas as amostras escritas nesta auditoria pelo mesmo assistente; A orientada pelas regras anteriores, B pelas mesmas regras mais campos do diretor RC2. O motor não escreveu automaticamente nenhum texto. A ordem é declarada após os textos, mas o avaliador que os produziu não está cego. Não incluir em histórico oficial.

### Amostra A

A cheia deixara galhos entre os pilares da ponte. Do lado de cá, o viajante viu uma mulher de avental escuro medir a largura de uma fenda. O barqueiro, sentado perto da água, recolhia a corda de amarração.

— Se a corrente baixar até o fim da tarde, podemos começar o reparo — disse ela.

— E até lá? — perguntou o barqueiro. — Há gente do outro lado precisando atravessar. Posso levá-la.

O cheiro de madeira molhada vinha da margem. Junto à base de um pilar, uma pedra deslocada revelava marcas que o viajante não reconhecia. Nenhum dos dois parecia saber ao certo de onde vinham.

— Tenho de achar uma peça de ferro que aguente o peso — continuou a artesã. O barqueiro apontou para a embarcação; havia espaço para mais uma pessoa.

1. Oferecer ajuda no reparo, entendendo o que falta.
2. Conversar com o barqueiro sobre a travessia e o preço.
3. Examinar a pedra e perguntar se alguém conhece as marcas.

Ação livre disponível.

### Amostra B

A ponte estalou antes que o viajante chegasse à margem. Não foi um ruído forte; bastou, porém, para que a mulher ajoelhada junto à cabeceira recolhesse a mão.

— A cunha, não o martelo. — Ela falou com o rapaz que remexia uma cesta de ferramentas. — Se bater aí, abre mais.

O barqueiro fez girar uma moeda entre os dedos.

— Tenho duas famílias esperando desde cedo. Se eu ficar olhando você consertar madeira, meus filhos jantam vento.

— Se amarrar o barco nesse pilar, talvez jantem também o barco.

Ele olhou a argola, examinou a fenda e foi levar a corda a uma árvore. Nenhum dos dois esperou a opinião do recém-chegado.

Entre as pedras arrancadas pela cheia havia uma face lisa, marcada por três linhas curvas. A artesã limpou o lodo com a ponta do avental.

— Isso já estava aqui antes da enchente?

— Sei lá. A água desenterra cada porcaria.

A mulher não insistiu. Voltou a medir a fenda, enquanto a primeira família se aproximava do barco.

1. Perguntar à artesã que recurso permitiria iniciar o reparo e negociar uma ajuda concreta.
2. Combinar com o barqueiro uma travessia, deixando o reparo seguir por conta dos moradores.
3. Ficar na margem e investigar as marcas com testemunhas, sem presumir sua origem.

Ação livre disponível.

### Análise qualitativa provisória

A e B respeitam agência e desconhecimento. B traz melhor oposição de interesses (subsistência vs. segurança), ações autônomas concretas e vozes diferenciadas sem exposição técnica. A é mais concisa e clara; B pode exagerar a graça em uma cena que peça urgência. Nenhuma afirma a origem da pedra. Nenhuma escolhe pelo protagonista. A não é uma falha deliberadamente ruim e B não prova superioridade universal. A = orientação RC1; B = orientação RC2. Uma leitura realmente cega por autor/leitores exige apresentar ambas sem rótulo, randomizar ordem e aplicar critérios antes de revelar origem. O teste `voice_probe` é lexical com três exemplos fáceis e uma abstenção, não substitui esse procedimento. Sem nota estética agregada.
