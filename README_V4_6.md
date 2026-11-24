# EIDORYN — A SEXTA LEI | Motor de Aventura Épica 4.6.0

**Motor de ficção interativa e continuidade causal, não simulador de exploração.**

## Comece aqui

- `docs/00_INSTRUCOES_PROJETO_V4_6.md` — contrato a aplicar nas instruções do Projeto.
- `docs/03_COMANDO_CHAT_JOGAVEL_V4_6.md` — comando a enviar ao chat da jornada.
- `docs/01_GUIA_DIRETOR_V4_6.md` — diretor épico, causalidade, mundo vivo e limitações.
- `docs/02_FICHAS_MUNDO_CAUSALIDADE_V4_6.md` — relações, geografia, cultura e construção.
- `docs/04_COMANDO_QA_V4_6.md` — auditoria sem modificar arquivos.
- `docs/05_RELEASE_NOTES_V4_6.md` — conteúdo adicionado e restrições.

## Demonstração offline verificável

```bash
cd eidoryn-engine
PYTHONPATH=engine python scripts/v46_epic_scene.py \
  --chapter cap005 --location loc_dois_sinos --day 21 --minute 450 \
  --intent 'Elion quer decidir o que fazer ao amanhecer'
PYTHONPATH=engine python -m unittest discover -s tests -q
```

O comando emite um pacote do Diretor (com segredos e metadados), **não a cena literária**. Nunca apresentar esse JSON ao jogador nem tratar suas propostas como fatos.

## Estado preservado

Cânone até Capítulo 1 (revisão 001). Capítulos 2, 3 e 4 são rascunhos, sem commit. Última cena registrada: 20 Brotar 843 às 20:47, quarto superior na Hospedaria dos Dois Sinos. Nenhuma decisão do Dia 5 foi registrada. Wiki não foi atualizada.

## Como funciona a engenharia

O código valida fontes e prepara uma cena consistente; ChatGPT precisa consultá-lo/acioná-lo em cada nova sessão. Sem execução em ambiente Python, o contrato pode orientar a narração, mas não há execução automática nem sincronização por magia. Salvamento só depois de ação de escrita e readback via Drive.
