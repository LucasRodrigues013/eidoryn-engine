# Matriz de transferência — somente engenharia
Consulta 24/11/2026, somente leitura, `cronicas/main` e `story-archive`. Tree main `047abd4692782cf3f026258fe686af9b4517d82c`; README `110428d22eeb6404022b2c0c94555b6ee898b530`; r26.2 audit `2389b81f972ca3f4ad882f08dafb196216b42d02`; literary_revision `ad62394ab93645091476299fe7d4396b63315253`; choice_intake `490bf37122539ddb51998b50a7ae305d1770d81f`; tests.yml `bff57d1e5825ba72bac709623573e50950092bad`; archive HEAD `f1d93c87ee4cd9f206d7cbe95c744b521d16cf06` e RESUME `3a330de72060c8b0ae7bff310d8d78e4f3bf1c3e`. São hashes de objetos, não os resultados dos testes EIDORYN. Auditoria r26.2 reporta 440 testes verdes em execução 45107394666, seis falhas adversariais antes das correções; não reexecutados nesta missão. Não inspecionei todo o histórico, logs brutos nem todos os PRs.

| Acerto | Evidência | Aplicabilidade → implementação | Teste v5 |
|---|---|---|---|
| HEAD vivo | README e HEAD/RESUME | projeção dinâmica, `ledger.head/resume` | 20,26,29 |
| Arquivo imutável e aprovação posterior | choice_intake, audit r26.2 | journal, hash, escolha literal + revisão | 19,21–27 |
| Separar prova literal de metadados | audit r26.2 | `span`, `channel`, auditoria de fonte | duplicate_options_and_invalid_evidence, hidden_evidence |
| Identidade estável, não fundir pessoas | audit r26.2 | registry, ator/ID, relação dirigida | 04–07,10 |
| Autoridade sem nerf | audit r26.2 | `arcane` preserva regra demonstrada | 11, power_time_stop_rule |
| Indícios editoriais, não nota estética | literary_revision, README | `literary_review`, revisão humana | 30 |
| Workflow mínimo | tests.yml | runtime independente, nenhum job obrigatório | execução CLI local, backup |

| Erro documentado | Causa/impacto | Prevenção | Regressão |
|---|---|---|---|
| Rascunho promovido sem aprovação | confusão de estados, perda de agência | disposição e gates separados | 02,19,22,23 |
| Snapshot antigo como verdade | fonte fora de vigência | ponte verificável, HEAD atual | 20,29 |
| Escolha reapresentada/inexistente | IDs e validação insuficiente | idempotência, escolha válida | 21,22,24 |
| Arco emocional repetido | ausência de encerramento | máquina de estados | 18 |
| Identidade/atributo confundidos | proveniência fraca | IDs e eventos tipados | 04,05,06 |
| Regras de poder alteradas | fórmula/limitação não provada | contrato e demonstrações | 11, power_time_stop_rule |
| Rumor/planejamento tratado como fato | fonte ou classificação inadequada | audiência, transmissão, proposta não grava | 06,07,13,16 |
| Ritmo burocrático e fórmula de magias | quotas/heurísticas usadas como mérito | avisos consultivos; não pontuar prosa | 30 (estrutural, não mérito estético) |
| Recibo enganoso | escrita sem readback | rollback + verificação independente | 19,23,25,27 |
| Deslocamento/cronologia | salto de cena sem métricas | duração e relógio | 08,09 |

A matriz contém princípios transferidos, não código ou nomes ficcionais das Crônicas. O motor novo foi escrito separadamente. Os riscos narrativos acima que só podem ser julgados por leitura humana permanecem abertos.
