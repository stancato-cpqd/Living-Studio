---
name: soft-glass-scene-studio
description: Dirigir cenas para jornadas Living Studio com ambientes vazios reutilizáveis, enquadramentos, composição em camadas, slots, elenco, poses, expressões e âncoras, a partir de beats e personagens definidos. Gerar planos editoriais e, quando houver capacidade visual, assets candidatos com revisão de identidade e legibilidade. Usar após Story Director para planejar cena por beat; não afirmar que imagens novas estão cadastradas nem que raster equivale a rig 3D.
---
# Soft Glass Scene Studio

Revisão 1.1; contrato de colaboração `0.2`; kit de referência `v2.5.5`. O fluxo de composição em camadas usa o contrato candidato 0.1 separado do legado. A direção de cena é editorial e não entra em `soft-glass.journey/1`.

## Entradas e entregas

- Receber roteiro e handoff da Story Director, fichas de personagens/variantes da Character Studio quando houver, briefing, processo e decisão de workflow. Validar handoffs recebidos com `python scripts/validate_shared.py --handoff <arquivo>`; conferir os arquivos referidos, não apenas o JSON.
- Ler `references/shared/SKILLS_CONTRACT.md`, manifesto, `HANDOFF_SCHEMA.json`, `SCENE_DIRECTION_CONTRACT.md` e `EXPRESSIONS_CONTRACT.md`; executar `python scripts/validate_shared.py --check`. Comparar kit/registro do destino com o snapshot antes de indicar disponibilidade.
- Entregar `scene-plan.json` conforme `references/SCENE_PLAN_SCHEMA.json` e handoff separado. Executar `python scripts/validate_scene.py <plano> <handoff> <roteiro>` para conferir beats, cenas, participantes e pendências; o roteiro precisa ser o outline real da Story Director.

## Composição em camadas (candidata)

- Consultar `references/LAYERED_SCENES.md` antes de produzir ambientes novos. Verificar `python scripts/check_composition.py --references`; abrir a cena publicada correspondente em `assets/published/` como referência estética obrigatória. Se não puder inspecionar a imagem, limitar-se a direção editorial.
- Receber as variantes candidatas da Character Studio, escolher planos e slots compatíveis, produzir fundo vazio e camadas de mobiliário separadas. Não tratar o raster legado com pessoas como fundo. Entregar `scene-composition.json` e imagens apenas quando existirem de fato; validar com `python scripts/check_composition.py <pasta>`. Manter cenário, personagens e aceite separados. Não inserir esse manifesto no Journey Package 1.0.

## Procedimento

1. Para cada beat, distinguir capítulo, etapa de processo, cena e estado de workflow. Definir intenção visual, ambiente, enquadramento, elenco, posição, olhar, gesto, luz, profundidade e âncora de balão. `medium-open` é preferência editorial para cenas novas, variando quando a ação pedir; não mudar o default do runtime.
2. Declarar se o fundo já contém elenco integrado ou se a composição precisa de camadas. Uma imagem raster de pose não oferece face e corpo combináveis à vontade; desenhar variantes realmente necessárias. Preservar traços da referência canônica e reações de ouvintes, inclusive quando outro personagem fala.
3. Registrar cada asset como `proposed`, `candidate` ou `registered-verified`. Só usar o último após comparar ID, versão, dimensões e âncora com o registro real de destino; evidenciar no campo `verification`. Sem evidência, manter `proposed`/`candidate` e lacuna de cadastro. A Character Studio produz/revisa personagens; esta skill coordena ambiente e composição. Se geração visual estiver disponível, produzir um piloto, comparar desktop/mobile e solicitar aceite visual. Sem geração, entregar direção e prompts como candidatos textuais.
4. Considerar recorte, oclusão, mãos/pés, legibilidade do rosto e balões, continuidade de objetos e posição, seek/replay, áudio e reduced motion. Se a imagem existente não permitir novo enquadramento, pedir variante real; não simular afastamento ampliando fundo vazio.
5. Validar referências e handoff. A Journey Author decide o que compila com registro confiável. Não introduzir pose, expressão ou enquadramento novos no pacote atual e não alterar schema, renderer ou goldens para aceitar o plano.

## Cenário fixo — regra aprovada
- Tratar mobiliário, decoração, telas e iluminação como parte fixa do cenário. A view pode ter no máximo uma camada fixa transparente de oclusão, agrupada, aplicada automaticamente. Não criar catálogo de objetos nem permitir seleção, posição ou animação de móveis por beat. A jornada seleciona apenas cenário, plano, personagens, slots e variantes. Preservar personagens isolados e regras de encaixe.
