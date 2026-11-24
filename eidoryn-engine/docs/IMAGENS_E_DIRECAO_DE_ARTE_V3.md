# Direção visual — Eidoryn

## Identidade visual original

Fantasia épica com linguagem visual de anime de longa-metragem, composição cinematográfica, arquitetura com materiais e engenharia plausíveis, natureza exuberante, figurinismo que traduz clima e profissão, magias luminosas que iluminam também o cenário. Nenhum personagem, cenário, logotipo ou composição protegida de outra obra deve ser replicado. Os cinco poderes são conceitos de abertura inspirados na referência fornecida; cenas, arte e lore permanecem originais.

## Gramática visual

- **Vale de Orvald:** manhã húmida, pedras antigas, ocre do pão, cobre em telhados, azuis frios no rio, gente ocupando primeiro plano.
- **Caldria:** cobre marítimo, mares cinza-esverdeados, velas vermelhas e azuis, mercados e reflexos em chuva.
- **Dravun:** ferro preto, basalto e neve, luz vulcânica discreta, dragões como indivíduos monumentais.
- **Letha:** verdes profundos, arquitetura viva, lanternas não elétricas, madeira e reflexos nas águas.
- **Novácria:** cristal, vidro colorido, bondes, ruas densas e design industrial; tecnologia arcana tem trabalho humano.
- **Namar:** poços, céu noturno e tecidos translúcidos, arquitetura para calor e frio, pátios e lanternas.
- **Asterfall:** planaltos, imensos observatórios, edifícios rituais e rastros astronômicos.
- **Talassar:** recifes, plataformas, pele salgada, cores oceânicas e criaturas marinhas enormes.

## Quando gerar

Marco de descoberta do local; apresentação de personagem central; criatura colossal; grande criação; decisão moral com imagem poderosa; fim de arco. Evitar uma imagem em todo turno, repetição de capa e quebra frequente de texto. Ilustrações têm ID de turno, prompt, variante, hash e direitos; arte é representação, não prova de nova informação canônica. Em cenas intimistas, optar por não gerar.

## Modelos e integração

Na aplicação própria, um gerador de imagens compatível pode criar arte original a partir de prompts de câmera, data, local, elenco e ação. **Gerar imagem só após gravar a cena em texto**; a falha visual não deve apagar a história. Opcionalmente armazenar em bucket privado com URL assinada. A API de imagens tem custo separado e exige credenciais; não está ativa na versão offline. O projeto reserva os campos `illustration_prompt` e `turn_id` para isso.

## Modelo de prompt (original)

`Original cinematic anime-fantasy illustration of [local], [date and weather], [characters: visual anchor], [action]. Architecture consistent with [region], inhabited streets, complex light, grounded perspective, authentic environment, atmospheric depth, no logos, no borrowed IP characters, no typography, widescreen 16:9. Preserve canonical costume details.`
