# EIDORYN v4.2 — Correção anti-nerf e direção literária (incremental)

**Compatível com a fundação v4.1**. Nenhum capítulo iniciado, nenhuma habilidade selecionada, sem alterações em mapas, cronologia, fichas ou eventos do usuário.

### Correções reais

- **Bug reparado:** `data/worldpack_v3.json` e `data/world_seed_v2.json` descreviam DRAGON LORD como mero candidato a comando; agora garantem ordens efetivas desde o primeiro uso.
- **Regressão evitada:** `scripts/rebuild_seed_and_pack.py` era uma fonte do nerf. Atualizado para não o reintroduzir quando reconstruir o catálogo.
- **Interface:** primeira descrição do poder foi alinhada; painel de cinco escolhas não promete menos do que entrega.
- **Direção literária:** adendo `docs/v4/09_DIRECAO_LITERARIA_OP_V4_2.md` vinculado aos dois narradores Python e ao prompt v4.
- **Auditoria:** `engine/literary_audit.py` e `scripts/audit_editorial.py` verificam fontes ativas e emitem alertas de qualidade sobre rascunhos; o gateway bloqueia afirmação inequívoca de nerf de DRAGON LORD antes do commit. Não substituem curadoria humana.
- **Estudo editorial:** `docs/v4/10_AUDITORIA_CRONICAS_METODO_V4_2.md` é análise de método, **não lore canônico**.

### Comandos offline

```bash
cd eidoryn-engine
python scripts/audit_editorial.py
python -m unittest discover -s tests -q
python scripts/audit_editorial.py --draft caminho/para/cena.txt --skill skill_bond
```

### Atualizar um Projeto do ChatGPT gratuitamente

Adicione **somente** `EIDORYN_ATUALIZACAO_PROJETO_V4_2.md` como nova fonte prioritária, ou cole seu conteúdo nas instruções do projeto. Os demais arquivos servem ao repositório/motor. **Não é necessário excluir a Bíblia v4.1 nem substituir o mapa.** Em caso de divergência sobre as cinco habilidades e direção editorial, v4.2 prevalece. O processo não sincroniza automaticamente arquivos: cada capítulo precisa de registro confirmado ou checkpoint manual.

### Infraestrutura

Nenhum commit remoto, acesso a repositório ou banco de nuvem foi feito nesta etapa. O pacote é um patch local e uma árvore completa para publicação posterior. GitHub e Supabase não são necessários para leitura no ChatGPT Project, mas gravação automática entre chats continua indisponível até a integração ser implementada e autorizada.
