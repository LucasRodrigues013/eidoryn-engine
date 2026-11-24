# EIDORYN — MOTOR V4.4 | MUNDO VIVO + DRIVE

Motor original v4.2 preservado e **ampliado** com `engine/experience_v44.py`, `engine/persistence_bridge_v44.py`, testes e documento `docs/v4/11_EXPERIENCIA_MUNDO_VIVO_V4_4.md`. Código Python local/offline; não substitui o conector do ChatGPT nem ativa nenhum processo externo sem execução.

## Segurança / continuidade

- Drive conectado: repositório EIDORYN separado e privado por padrão; `00_CONTROLE/HEAD.json` decide a revisão vigente.
- Ficha Elion/Capítulo 1 em fontes pendentes, não alterada no checkpoint v4.2 PRE_GAME rev000.
- FECHAR SESSÃO = snapshot de rascunho no Drive com checksum, **não commit**.
- FECHAR CAPÍTULO = estágio, verificação, upload, readback, atualização de HEAD por último, recibo, backups imutáveis e espelho opcional na Library.
- **Wiki congelada**. Copiar para Drive não altera conteúdo nem torna a página pública na web.
- Narrativa sem XP. Sistema Observador, missões-guia principais opcionais, consequências causais e mundo que progride ao longo do tempo ficcional.

## Ferramenta local

`python eidoryn-engine/engine/persistence_bridge_v44.py verify --checkpoint checkpoints/checkpoint_rev000.json`

`python eidoryn-engine/engine/persistence_bridge_v44.py stage --checkpoint checkpoints/checkpoint_rev000.json --packet PREENCHIDO_PELO_CHAT.json --out CANDIDATO`

A ferramenta nunca chama Google Drive, não escreve na Library e não substitui o usuário no fechamento do capítulo.

## Testes

Na pasta `eidoryn-engine`: `PYTHONPATH="$PWD:$PWD/engine" pytest -q`.

Referências do aplicativo OOC obtidas das listagens públicas. Vídeo `aNvEtEENHPQ` inacessível nesta sessão; nada foi atribuído a ele sem evidência.
