# Publicação alternativa — quando o conector GitHub ainda não enxerga o repositório

## Primeiro caminho: autorizar o GitHub no ChatGPT

Configurações → Plugins → GitHub → gerenciar acesso a repositórios → selecionar `LucasRodrigues013/eidoryn-engine` → salvar. Verificar se a instalação do app do GitHub foi concedida e se o repositório está visível com permissões de leitura/escrita. Depois podemos publicar em branch de revisão.

## Segundo caminho: publicar em computador pessoal, sem compartilhar senhas

1. Descompactar `EIDORYN_ENGINE_MUNDO_VIVO_V3.0.zip` em pasta local.
2. Abrir terminal com Git autenticado na sua própria máquina.
3. Executar:

```bash
git clone https://github.com/LucasRodrigues013/eidoryn-engine.git
# Copie os ARQUIVOS de eidoryn_engine_v3/ para dentro de eidoryn-engine/
cd eidoryn-engine
git checkout -b feat/eidoryn-foundation-v3
git add .
git status --short
# Confira se .env, bancos .sqlite3, chaves privadas NÃO aparecem.
git commit -m "feat: Eidoryn v3 world bible, story runtime and continuity tests"
git push -u origin feat/eidoryn-foundation-v3
```

4. Abra Pull Request para `main`, valide o workflow de testes, revise e faça merge.

**Atenção:** confie no repositório somente se for privado, especialmente antes de guardar fichas confidenciais do diretor e detalhes não revelados. Banco vivo de campanha e segredos não devem ser versionados em GitHub. Para banco online use autenticação, RLS, backup e uma aplicação intermediária.

## O que NÃO fazer

- Não enviar `OPENAI_API_KEY` ou senha do Supabase em chat, código ou arquivo público.
- Não copiar o arquivo SQLite de campanha para o repositório como alternativa improvisada de sincronização.
- Não ativar a API local em `0.0.0.0` ou expor a internet sem gateway HTTPS e autenticação de produção.
- Não afirmar que um arquivo ZIP enviado a uma conversa publicou automaticamente algo no GitHub.
