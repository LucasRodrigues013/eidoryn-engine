# EIDORYN v4.1 — Pré-implantação segura

## Status confirmado em 2026-11-10

- GitHub: o proprietário autenticado é `LucasRodrigues013`. A tentativa de acessar `LucasRodrigues013/eidoryn-engine` recebeu 404 e as instalações autorizadas vieram vazias. **Nenhum commit remoto realizado.** O usuário precisa dar permissão do GitHub App ao repositório.
- Supabase: a conta tem a organização `LucasRodrigues013's Org` (`sbqaarfcwrnythqwoztk`), mas **zero projetos disponíveis**. Seleção da organização/custo de criação deve ser confirmada antes da criação.
- Nenhum token de acesso foi inserido neste pacote. Não cole `service_role`, OpenAI API key ou tokens em chats, repositórios ou clientes públicos.

## Conceito de salvamento automático

1. A interface autenticada identifica mundo e jogador.
2. Consulta revisão e eventos recentes antes de narrar.
3. Narrador gera texto em terceira pessoa e propostas de mudanças estruturadas.
4. Motor verifica continuidade, horário, localização e autorização.
5. Transação no PostgreSQL grava cena, eventos, estado e revisão, verificando idempotência por `turn_id`.
6. Somente após COMMIT confirmado devolve cena com a revisão e indicador de salvamento.
7. `EIDORYN · RETOMAR` consulta o estado, mas não inicia narrativa até comando explícito.

## Implantação (ainda não executada)

- [ ] Autorizar GitHub App para o repositório correto (após confirmação, testar leitura/escrita).
- [ ] Confirmar organização, região e eventual preço do Supabase; criar projeto com consentimento.
- [ ] Revisar esquema `sql/020_cloud_v3.sql`; implementar adaptador PostgreSQL transacional.
- [ ] Isolar dados do diretor (segredos) com RLS, autenticação real e controle por dono.
- [ ] Implantar gateway autenticado com TLS, segredos guardados no servidor.
- [ ] Testar commit, concorrência, timeout, idempotência, rollback e restauração de backup.
- [ ] Testar leitura/gravação a partir de outra sessão e dispositivo.
- [ ] Só declarar AUTOMÁTICO após teste real ponta-a-ponta.

## Protagonista: nenhum dado deve ser atribuído pela IA

Toda a identidade, idade, aparência, personalidade, pontos (se o usuário desejar) e uma entre as cinco habilidades ficam como PENDENTES. Nenhuma cena principal é gerada nem salva como canônica antes de o usuário escolher. A terceira pessoa é o modo narrativo padrão.

## GitHub não é diário transacional

Use GitHub para versões do mundo, código, imagens editoriais e regras (sem estado privado). Use PostgreSQL para gravação por turno; usar um commit GitHub por cena cria conflitos, custo operacional, risco de informações pessoais e complexidade desnecessária.
