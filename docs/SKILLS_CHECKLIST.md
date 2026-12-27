# Living Studio — checklist das skills

Atualizado em 2026-12-12. Escopo: pacotes candidatos de projeto, ainda não instalados. `[x]` significa verificação executada nesta revisão; não equivale a aprovação do conjunto para uso final.

## Contrato e coerência

- [x] Definir contrato editorial compartilhado v0.2, separado de `soft-glass.journey/1`.
- [x] Definir `HANDOFF_SCHEMA.json` com produtor, artefato, entradas, decisões com procedência, lacunas e evidência de validação.
- [x] Embutir cópias idênticas do contrato, schema, manifesto, dois adendos e oito contratos selecionados do kit nos dois ZIPs existentes.
- [x] Verificar hash dos arquivos compartilhados e de todos os oito contratos do kit em ambos os ZIPs.
- [x] Rejeitar handoff com baseline errado, referência insegura e estado `validated` sem teste/evidência.
- [x] Adaptar as quatro candidatas ao protocolo 0.2 e testar a passagem dos handoffs nos exemplos de atendimento e software; uso em conversa real ainda pendente.
- [ ] Conferir todos os contratos com a instalação real do player antes de declarar compatibilidade operacional.

## Skills existentes

- [x] Journey Author r2 lê contrato comum e valida handoffs recebidos antes de integrá-los.
- [x] Character Studio r2 separa proposta só textual de pacote com imagens; a proposta editorial não recebe `character.json` nem alegação de validação de imagens.
- [x] O validador da Character Studio rejeita `approved` no manifesto de rascunho. Aceite humano e registro na plataforma continuam estados externos com evidência própria.
- [x] Declarar Pillow e jsonschema como dependências da Character Studio.
- [x] Testar pacote de imagem candidato válido e rejeição de `approved`; testar handoff válido/inválido nos dois pacotes.
- [x] Recriar ZIPs, conferir CRC e registrar fonte em snapshot Git do projeto.
- [ ] Testar Character Studio em criação visual real, comparação de identidade e aceite humano.
- [ ] Executar compilação e importação real pela Journey Author com dependências do kit no ambiente de destino; não confundir validação do handoff com G09 concluído.

## Skills novas e jornada do zero

- [x] Criar candidata Process Designer: caso, processo opcional, etapas e premissas identificadas; contrato/handoff e dois exemplos validados estruturalmente. Uso conversacional e aceite seguem pendentes.
- [x] Criar candidata Workflow Designer: opção sem quadro e perfil de atendimento validado no schema e reducer; replay de cenário e cadastro no destino pendentes.
- [x] Criar candidata Story Director: outlines de atendimento e software com capítulos, beats, cursores e eventos do catálogo; conversão/compilação ainda pendentes.
- [x] Criar candidata Scene Studio: planos de ambiente, enquadramento, composição, participantes, âncoras e assets propostos; dois casos passaram validação cruzada com beats. Piloto e QA visual pendentes.
- [ ] Executar caso de atendimento iniciado apenas com uma ideia, incluindo opção sem quadro visível.
- [ ] Repetir com caso de software e detectar pressupostos específicos de CPQD fora do contexto.
- [x] Conferir nos exemplos a passagem `process → workflow opcional → story → scene`, com IDs, lacunas, decisões e baseline preservados. O briefing em conversa, Character Studio e integração final ainda precisam de teste conjunto.
- [ ] Instalar as seis skills somente depois dos testes conjuntos e da revisão do usuário.

## Repositório de projeto

- [x] Preservar r1 e registrar o código fonte das duas skills r2 em snapshot Git local do projeto.
- [x] Receber a URL `stancato-cpqd/Living-Studio` e confirmar acesso ao repositório privado.
- [x] Inventariar os cinco arquivos da pasta Drive `Living Studio` e comparar SHA-256 dos downloads com as cópias de trabalho; todos coincidiram. Preparar localmente o kit e a skill histórica expandidos, as skills r2 e documentos em árvore de 853 arquivos; `verify_frozen.py` passou para 237 arquivos.
- [x] Confirmar acesso e publicar a árvore preparada como arquivos individuais; ZIP interno expandido, com hash original documentado.
- [x] Mesclar a importação inicial; passar a versionar alterações futuras em branch/PR.

## Evidência e limites

Os testes locais confirmaram hashes, sintaxe Python, validação positiva/negativa dos handoffs e do pacote de imagens. A Process Designer candidata também passou na verificação de contrato compartilhado e em dois mapas estruturais (atendimento ilustrativo e software sem processo). Uma proposta textual não é submetida ao validador de imagens. O compilador completo e a importação ainda não foram testados; não há comprovação da experiência visual dinâmica. Expressões e poses no palco continuam dependentes de implementação no player. Os arquivos do Drive foram verificados e publicados em forma expandida no GitHub.

## Autoria formal (#189) — checklist operacional

- [ ] Selecionar criar/revisar/recorte editorial, resolver ID e revisão exata.
- [ ] Registrar propósito, fronteira, fontes, decisões, autoridade e lacunas em
  authoring.json; obter revisões de escopo, detalhe, normas, visual e prévia.
- [ ] Modelar artefatos, operações, condições, critérios, grafo e papéis com
  consistência semântica. RACI quando aplicável; continuidade entre sucessoras.
- [ ] Declarar opcionais somente quando necessários, validar referências
  (guias, habilitadores/ganhos, relevância, mapas, personagens, Gestão do Fluxo
  e replay). Ausência não herda dados de outro processo.
- [ ] Gerar família e changelog, preservar IDs e snapshots já publicados,
  vigência e vínculos históricos. Validar handoffs e lacunas bloqueantes.
- [ ] Gerar prévia isolada com o adaptador, registro e build ativos, validar
  publicação simulada e relatórios; não alterar a publicação real.
- [ ] Revisar mapa, clássico, fichas, busca, histórico, versões, BPMN/Markdown/ZIP,
  links diretos e retorno, teclado, desktop/mobile, temas em Chromium/WebKit.
- [ ] Verificar CI por impacto, regressões e evidência real; distinguir
  validação técnica, visual e aceite normativo. Não declarar aprovação,
  publicação ou instalação sem autorização.

Consulte `skills/soft-glass-process-author/references/FORMAL_AUTHORING.md`,
`tools/process_studio/README.md`, `process-content/README.md`,
`design-system/` e `docs/CI.md` para regras de implementação e verificações.
O [contexto de Desenvolver Software](PROCESS_DESENVOLVER_SOFTWARE_CONTEXT.md)
não deve ser reutilizado como norma de outras famílias.
