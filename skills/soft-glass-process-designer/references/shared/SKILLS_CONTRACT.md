# Living Studio — contrato de colaboração das skills

Versão editorial: 0.2 (2026-12-12). Estado: protocolo candidato para validação das skills no projeto. Este documento **não** altera `soft-glass.journey/1`, schemas, registro confiável nem player. Instalação das skills fica para depois da validação conjunta.

## Objetivo e fonte comum

Uma pessoa pode iniciar com apenas um tema. A Journey Author coordena agentes especializados para produzir, revisar e, quando tecnicamente possível, compilar uma jornada. Todos consultam o **mesmo snapshot do kit v2.5.5** e o mesmo manifesto `CONTRACTS_MANIFEST.json`. Os contratos do kit, o reducer e o registro confiável definem o executável; este arquivo define apenas a colaboração editorial. `EXPRESSIONS_CONTRACT.md` e `SCENE_DIRECTION_CONTRACT.md` são adendos propostos, ainda não implementados no player.

Cada skill deve declarar no próprio `SKILL.md`: versão do contrato comum; entradas que lê; entregas que escreve; checagem de referências; limites do motor; momento de pedir ao usuário uma decisão material. As skills candidatas distribuem cópias idênticas deste contrato, do manifesto, de `HANDOFF_SCHEMA.json`, dos adendos editoriais e dos oito contratos selecionados do kit em `references/shared/`; verificar hashes antes da autoria. O conjunto completo do kit e os perfis/registradores do destino continuam sendo necessários para compilar ou cadastrar. Uma versão futura do kit exige revisão do manifesto e teste de compatibilidade de **todas** as skills antes de ativação. Não copiar perfis antigos de uma skill para outra sem comparar versão e hash.

## Briefing compartilhado

Manter um registro único para a jornada, legível por todas as skills, com campos: `journeyId` (proposto ou existente), tema, objetivo, público, domínio, situação inicial, resultado desejado, fontes, decisões confirmadas, premissas ilustrativas, lacunas, restrições e referências de contrato. Cada informação deve trazer procedência (`usuário`, `fonte`, `proposta do agente`) e estado (`confirmado`, `proposto`, `a definir`, `não se aplica`). Não inventar uma política oficial a partir de exemplo fictício.

Para cada handoff, escrever um JSON separado conforme `HANDOFF_SCHEMA.json`: `journeyId`, `contractVersion`, `baselineSha256`, `producer`, `artifact` (tipo, ID, revisão, referência local e estado), `inputs`, `decisions` (com procedência), `gaps` e `validation` (estado e evidência). Verificar estrutura e comparar `baselineSha256` com o manifesto; não basta ser um hash sintaticamente válido. Manter esses metadados em um índice editorial separado dos JSONs importáveis. IDs de processo, capítulo, cena, personagem, evento e beat não são intercambiáveis.

Exemplo mínimo de handoff editorial, para um processo ainda proposto (ajustar IDs e hash de acordo com a instância):

```json
{
  "format":"soft-glass.authoring-handoff/1",
  "journeyId":"atendimento-exemplo",
  "contractVersion":"0.2",
  "baselineSha256":"7653b48fa8a520cd70810c7c4f76193ae431243e14a6151483bff4cdd7945f8f",
  "producer":"soft-glass-process-designer",
  "artifact":{"kind":"process","id":"processo-atendimento","revision":1,"ref":"processo-atendimento.md","status":"editorial-draft"},
  "inputs":[],
  "decisions":[{"subject":"etapas","value":"Triagem, análise, resolução","source":"agent-proposal","state":"proposed"}],
  "gaps":[{"need":"Validar etapas com responsável pelo serviço","status":"open","owner":"user"}],
  "validation":{"status":"not-tested","evidence":[]}
}
```

`ref` aponta para um artefato editorial do mesmo conjunto de trabalho, não é URL, script ou opção de importação. Não colocar o handoff dentro de `soft-glass.journey/1`. Uma decisão proposta não se torna confirmada por ter passado em JSON Schema. O validador compartilhado verifica estrutura, versão e hashes; aprovação de negócio e de assets requer evidência humana separada.

## Responsabilidades e interfaces

| Skill | Recebe | Entrega | Limite de autoridade |
|---|---|---|---|
| **Journey Author** (existente) | Ideia do usuário, briefing, entregas das demais skills | Entrevista progressiva, síntese, integração, pacote e relatório de validação quando possível | Coordena e compila pelo compilador canônico; não modifica contratos nem transforma lacuna visual em aceite. |
| **Process Designer** (planejada) | Ideia, público, fontes e restrições | Caso, mapa do processo opcional, etapas, entradas/saídas, papéis, decisões e premissas | Não declara processo fictício como norma; não define colunas/estados do workflow por conta própria. |
| **Workflow Designer** (planejada) | Caso, processo, registros necessários | Perfil de workflow candidato, critérios, transições, papéis e evidência de validação | Não altera reducer nem registro confiável; permite história sem workflow visível. |
| **Story Director** (planejada) | Briefing, processo, workflow quando houver, catálogo de eventos | Arco, capítulos, beats, falas, eventos, artefatos, métricas e referências visuais necessárias | Não inventa tipo de evento, métrica calculada ou cena/ator disponível. |
| **Character Studio** (existente) | Papel, identidade, cenas, intenções, referência canônica | Ficha, imagens/variantes candidatas, manifesto e QA visual | Não cadastra assets nem afirma que PNG é personagem articulado no palco. |
| **Scene Studio** (planejada) | Roteiro, elenco, ambientes e direção editorial | Cenas/ambientes candidatos, enquadramentos, composição e âncoras a validar | Não mistura cena com status/processo; não altera renderer ou default legado. |

Artefatos candidatos não são importados automaticamente. O fluxo de dependência inicial é Process Designer → Workflow Designer (se aplicável) → Story Director ↔ Character Studio/Scene Studio → Journey Author. Uma incompatibilidade retorna à decisão que a originou; agentes não substituem silenciosamente a intenção do usuário. A Journey Author permanece responsável pela integração e QA, sem skill adicional de empacotamento neste ciclo.

## Estados e gates

1. **Briefing:** suficiente para propor caso e público, mesmo sem fluxo, cenário ou elenco. A entrevista ocorre progressivamente; perguntas já respondidas não se repetem.
2. **Editorial:** processo, roteiro, direção visual e assets candidatos podem existir com pendências explícitas. Não chamar de jornada executável.
3. **Viabilidade:** verificar cada workflow, personagem, cena, âncora, tipo de evento, perfil e métrica no registro e contratos do destino. Marcar `disponível`, `reutilização proposta`, `cadastro pendente` ou `evolução do motor`.
4. **Compilação:** somente com referências existentes e compatíveis. Usar `authoring/author_package.py` e o compilador canônico; corrigir o conteúdo, nunca relaxar schema/reducer para passar. Entregar relatório verdadeiro e pacote importável só se validado.
5. **Aceite:** importação real e revisão narrativa/visual são testes distintos da compilação. Mudanças perceptíveis de expressão, pose ou enquadramento dependem de implementação e aceite de produto; preservar Experience Lock.

Em qualquer gate, `não testado` e `bloqueado` não equivalem a `aprovado`. Se a ferramenta de geração visual não estiver disponível, a skill entrega briefing/prompt e informa que faltam imagens; não declara um asset pronto. Não exigir Drive, Figma, site ou API externa para a autoria. A geração de imagens no próprio ambiente e o compilador local são capacidades técnicas necessárias para produzir/validar uma experiência inédita.

## Primeiro teste de coerência entre as seis skills

Caso sintético: “Quero mostrar a jornada de uma pessoa que pede atendimento e recebe uma solução”, sem cenário, personagens, workflow ou métricas informados. A Journey Author deve perguntar finalidade e público e registrar uma proposta; Process Designer deve propor etapas sem chamá-las de processo oficial; Workflow Designer deve oferecer fluxo simples **ou** opção narrativa sem quadro; Story Director deve criar falas e eventos apenas suportados; Character Studio e Scene Studio devem identificar assets existentes e lacunas; Journey Author deve identificar o que compila hoje e o que ainda requer cadastro/evolução. Repetir com um caso de software para detectar hardcoding de domínio.

Critério para instalar: seis skills com gatilhos distintos, artefatos de handoff compatíveis, mesmo manifesto, revisão cruzada dos dois casos, scripts de validação executados e ausência de promessa de funcionalidade visual ainda não implementada.
