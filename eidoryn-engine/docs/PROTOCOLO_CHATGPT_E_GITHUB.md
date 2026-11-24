# EIDORYN · RETOMAR — Protocolo de interfaces e persistência

## Palavra de comando

`EIDORYN · RETOMAR` é uma **convenção de interface**, não um comando nativo de ChatGPT. Uma integração correta deve identificar o `world_id`, autenticar a pessoa, ler `revision`, `last_hash`, data, local e cenas recentes, buscar eventos/entidades relevantes e verificar integridade antes de narrar. Se a integração não existir ou falhar, deve dizer exatamente que o estado remoto não foi recuperado. Nunca inventar uma continuação sob a aparência de memória verificada.

## Ordem de fontes de verdade

1. Dados de campanha transacionais (`turns` + `events` + estado reconstruído); 2. base estática canônica Git/atlas/versionamento; 3. decisões desta mensagem; 4. memórias textuais aproximadas do modelo. Em conflito, parar e sinalizar, não corrigir silenciosamente.

## Como começar a integração

- GitHub: autorizar o aplicativo conectado a `LucasRodrigues013/eidoryn-engine` em configurações de instalações. Publicar apenas arquivos de código/atlas, sem `.env` e sem estado privado do jogador.
- Supabase: confirmar organização, projeto, preço e região; aplicar esquema numa instância de teste, testar RLS e transações.
- Gateway: adaptar `engine/chronicle.py` de SQLite para um serviço transacional PostgreSQL autenticado; registrar `world_id` por usuário e revisões.
- ChatGPT: utilizar conector/app personalizada que efetivamente exponha funções de consultar, escrever e confirmar commits. A simples presença de repositório GitHub não habilita gravação automática em cada resposta.
- API/app: renderizar história com o gateway `POST /v1/generate`, que retorna `saved:true` somente quando o banco confirma.

## Salvamentos por geração

Cada cena importante escreve texto completo, data, hora, lugar, protagonista, eventos de estado, memória, evento de facção quando relevante, proposta de ilustração e versão. Não usar `memory summary` como único armazenamento. Falha no banco = cena não marcada salva. Em timeout de rede, consultar `GET /v1/turns/{turn_id}` antes de reexecutar uma geração paga.

## Auditoria periódica

Semanalmente ou após marcos de capítulo, executar verificação de hash, replay, controle de referências, dados faltantes e resumo de personagens. Em produção, comparar backup restaurado com estado ativo, verificar isolamento de usuários e divergências entre narrativa escrita e projeção de eventos.

## Escopo da conexão atual

GitHub: conta conectada à ferramenta, mas repositório alvo retornou 404 por falta de acesso de instalação. Supabase: uma organização foi localizada, porém a lista de projetos estava vazia. Nenhum serviço backend remoto foi criado ou implantado por este pacote. Implantação não é sinônimo de escrever SQL ou disponibilizar ZIP.
