# Comandos rápidos EIDORYN v4.4

| Comando | Responsabilidade | Efeito persistente |
|---|---|---|
| `EIDORYN · RETOMAR` | Jornada | lê HEAD/estado/crônica/último rascunho; não grava |
| `EIDORYN · CONTINUAR` | Jornada | produz cena como texto; não é automaticamente commit |
| `EIDORYN · OOC: ...` | Jornada | instrução editorial fora do personagem; não avança mundo |
| `EIDORYN · SISTEMA` | Jornada | solicita voz diegética do Observador / convites sem XP |
| `EIDORYN · MUNDO` | Jornada | consulta mundo público e informações descobertas |
| `EIDORYN · FECHAR SESSÃO` | Jornada | grava rascunho privado em Drive com checksum; não altera revisão |
| `EIDORYN · FECHAR CAPÍTULO` | Jornada | valida, faz backup, grava capítulo e checkpoint, atualiza HEAD por último, confirma |
| `EIDORYN · AUDITAR JORNADA` | QA | compara HEAD/Drive/Library/snapshots e produz laudo |
| `EIDORYN · ATUALIZAR WIKI` | QA ou Jornada mediante pedido | única autorização para mudar a wiki publicada |

**Em cada chat novo**, enviar comando `EIDORYN · MODO JORNADA V4.4` e `EIDORYN · RETOMAR`.
