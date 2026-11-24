# EIDORYN — Motor de Mundo Vivo v4.5

> **Implantação editorial/técnica, não execução contínua em nuvem.** O objetivo é uma aventura épica, de liberdade absoluta para Elion e autonomia causal para as outras vidas do mundo. Sem XP, sem nerfs, sem narrador improvisando o estado inteiro a cada turno.

## Entregue nesta versão

- Motor v4.4 integral preservado, incluindo os módulos legados, testes, atlas, código local e documentação.
- **Diretor Central** em `eidoryn-engine/engine/world_director_v45.py`: prepara contexto causal e verificável para cena; controla fronteira entre cânone, lore, rascunho e proposta; veta decisões do protagonista sem autorização; propõe movimentação fora da câmera apenas com causa e fonte.
- **Observador** em `engine/observer_v45.py`: sistema de missões com status, histórico, orientação opcional, edição auditável de convites, aceitação exclusiva do jogador, sem XP e sem cumprir uma missão por decreto.
- **Projetos e cidades** em `engine/construction_v45.py`: fases de estudo, negociação, projeto, construção, uso e manutenção; CREATION tem efeito material pleno, sem criar submissão das pessoas.
- **Registro do mundo** `data/v45/world_registry.json`: 13 personagens, 12 lugares, 8 fios abertos, 7 rotinas candidatas, 4 maravilhas exploráveis, 3 rastros de CREATION, 2 convites propostos pelo Observador. Cada item possui fonte e grau de confirmação. Rascunhos dos Dias 2/3 não viram cânone.
- **Console** `scripts/v45_scene_console.py`: gera briefing de cena sem inventar eventos nem escrever no Drive.
- **Contratos e roteamento** nos documentos desta versão, adequados ao chat jogável e ao chat auditor.

## Estado canônico protegido

**Google Drive continua fonte de verdade, HEAD rev001 e checkpoint SHA-256 lógico `c9b79dedd2bacfd35a50da4e686f275e0f1c19782a368b1f5a5fada2311d8947`.** Capítulo 1 confirmado; capítulos 2 e 3 permanecem rascunhos. O registro derivado serve para continuar e planejar, jamais para retro-canonizar.

**Wiki v4.3 congelada.** Nenhum arquivo de wiki foi alterado.

## Uso offline local (com exemplos)

```bash
cd eidoryn-engine
python -m unittest discover -s tests -q
python scripts/v45_scene_console.py \
 --checkpoint /caminho/09_CHECKPOINT_CANONICO.json \
 --chapter cap003 --location loc_dois_sinos --day 19 --minute 1268 \
 --intent 'Elion deseja continuar a partir da noite do Dia 3' --include-drafts
```

A saída do console é um plano **privado para o narrador**, não substitui a prosa literária nem constitui um evento. Requer acesso ao arquivo do checkpoint para comparar revisão e hash.

## Como conectar ao chat jogável

1. Aplicar `docs/01_INSTRUCOES_PROJETO_V4_5.md` nas instruções do Projeto (ação manual no ChatGPT).
2. No chat narrativo, usar o comando em `docs/03_COMANDO_JOGAVEL_V4_5.md`; fazer o chat ler primeiro o `HEAD`, depois as fontes da v4.5 e ambos os rascunhos.
3. Antes de cada cena o Diretor prepara a cena por essas regras. Se o ambiente tiver Python, pode executar o console; se não, construir o briefing interno com os mesmos campos usando os documentos do Drive e admitir a limitação. **Não alegar que o código executou quando não executou.**
4. Ao `FECHAR SESSÃO`/`FECHAR CAPÍTULO`, usar o protocolo v4.4 já verificado, incluindo readback e `HEAD` por último. O motor v4.5 não possui automação em background nem novo backend Google Drive embutido.

## Limitações e melhorias futuras

Não houve implantação de um serviço online continuamente ativo, nem integração automática do runner Python com cada geração da conversa ChatGPT. Nem toda fonte das fichas representa um compromisso narrado; vários dados são candidatos ou informação estática de lore. O número de testes prova funções locais, não a confiabilidade de cenários longos com múltiplos chats simultâneos. A cadeia de capítulos 2 e 3 ainda precisa ser fechada na ordem; o HEAD canônico não foi alterado por esta versão técnica.
