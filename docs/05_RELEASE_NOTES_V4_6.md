# EIDORYN v4.6.0 — Notas de lançamento

**Tipo:** evolução editorial/engenharia; sem retcon, sem capítulo narrado ou commit canônico.

**Tese:** "Aventura épica primeiro, simulação de mundo a serviço da história". Mantém a mesma realidade, personagem, autoridade de CREATION, direito do jogador e todas as decisões já narradas.

**Novos módulos testáveis:** `epic_memory_v46`, `causal_director_v46`, `social_lives_v46`, `realm_atlas_v46`, `independent_world_v46`, `epic_observer_v46`, `adventure_arcs_v46` e `epic_scene_v46`. Novo CLI `scripts/v46_epic_scene.py`.

**Novos arquivos de referência:** `data/v46/social_dossiers_v46.json`, `regional_atlas_v46.json`, `causal_index_cap004_v46.json` e `adventure_arcs.json`. São gerados/curados a partir da revisão 001, dos rascunhos 2–4 e das regras de mundo. Não alteram os fatos. Um registro de afeto inicial `unknown` significa **não estabelecido**, não indiferença declarada.

**Persistência:** HEAD rev001 preservado, índice cap002–cap004 preservado, cap004 bruto preservado. Para outros chats há novo ponteiro `MOTOR_ATIVO.json` e contrato de leitura. Fechamento de sessão/capítulo continua exigindo operações do conector com recibo. A fonte primária é Google Drive; Library é cópia secundária.

**Limitações ainda reais:** ChatGPT não invoca automaticamente o Python armazenado no Drive em toda resposta; não há daemon 24/7, simulação de background nem transação ACID distribuída no Drive. O CLI prepara contexto, não escreve ficção sozinho. A integração end-to-end com novas conversas, o comportamento literário de longo prazo e a ativação de instruções nas configurações do Projeto ainda exigem validação em sessões reais. Avisos `ResourceWarning` de código legado SQLite podem permanecer.

**Não aplicado:** wiki, história/Capítulo 5, checkpoint, personagens enamorados por decisão do motor, missões do Sistema declaradas como aceitas. Nada disso ocorreu.
