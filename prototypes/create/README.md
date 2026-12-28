# Create — protótipo CE-01 / CE-02 e modelagem visual (#127)

Aplicação experimental React + TypeScript / Vite, isolada do build público. Rodar com Node 22.18+ ou 24:

```sh
npm ci
npm test
npm run build
npm run dev
```

A fixture fictícia de manutenção de bicicletas é um exemplo reduzido criado para o formato experimental deste protótipo, não o pacote normativo da #189. Não há escrita no Git ou no core pela interface. A edição fica em memória; use Salvar neste navegador para guardar explicitamente uma minuta local, Restaurar minuta para recuperá-la ou exporte o JSON para transportar a minuta. JSONs normativos não são aceitos. A importação valida estritamente formato, propriedades, IDs, limites e referências. Os formatos experimentais /1 e /2 são migrados para /3 sem inferir novos nós, relações ou posições; /1 recebe lista de transições vazia. CSS provisório a alinhar com design system e frontend da #181 antes da integração.

## Operações

CE-01: minuta vazia, exemplo, seleção por árvore/canvas, editar nome/descrição, criar macros/atividades, desfazer/refazer, listar mudanças, validar estrutura experimental, importar/exportar.

CE-02 (recorte): visões independentes Estrutura e Fluxo. O grafo usa React Flow (@xyflow/react, dependência fixada), nós arrastáveis com zoom/pan e setas explícitas; clique em Conectar atividades e escolha origem/destino, arraste da saída para a entrada, ou use o formulário de transição. Selecione uma seta ou a listagem lateral para editar origem, destino, tipo e condição ou remover. O tipo sem condição, condicional (texto obrigatório) ou Senão (alternativa) tem distinção visual; ciclos entre atividades são permitidos. IDs de transições estáveis, alterações, remoção e histórico; a posição no canvas é persistível na minuta e não altera a semântica. Não se permite auto-loop, mais de uma seta na mesma direção para o mesmo par ou mais de um Senão por origem no protótipo. Alertas: Senão sem condição alternativa, saída sem condição combinada com demais saídas. Não representa lógica de execução de paralelismo ou avaliação automática de condições.

Modelagem visual ampliada (/3): eventos de início e fim, pontos de decisão, abertura e reunião de paralelismo, avisos estruturais e edição dos respectivos nós/transições. Atividades podem mudar de macroatividade mantendo seus IDs e relações, ser reordenadas, duplicadas (sem duplicar transições), ou excluídas; a exclusão em cascata exige confirmação e pode ser desfeita. Macros e controles também podem ser excluídos. Layout automático determinístico, compacto e tolerante a ciclos, com roteamento orientado pela geometria dos nós; cruzamentos ainda são possíveis. Posições manuais são armazenadas no JSON e na minuta local quando salva. O paralelismo e os eventos são representação visual, não execução BPMN. 

Catálogos, RACI, validação canônica Python, publicação e governança não estão implementados. A minuta não é um pacote publicável.

## Evidência local

- 15 testes automatizados aprovados: operações originais, migrações, round trip /3, integridade de transições, controles, movimentação e reordenação, duplicação, exclusão em cascata, desfazer e refazer, layout determinístico e posições persistidas.
- Typecheck e build Vite aprovados (aviso de bundler sobre diretiva use client da biblioteca, sem falha).
- Chromium: criação de decisão, movimentação, reordenação, duplicação, exclusão e desfazer; posição arrastada de (320,0) para (403,133), salva, recarregada e recuperada. Canvas final do exemplo com 14 nós e 17 transições renderizadas. Matriz mobile/teclado e regressão geral ainda pendentes.

## Integração de autoria oficial — etapas 2 e 3

A homologação abre o processo Desenvolver Software a partir da revisão vigente no checkout do PR (26.12.19; 7 macroatividades, 32 atividades). Não confundir a base fixa da minuta com a vigência de uma main que avançou depois do ponto de origem da branch. A ferramenta usa a fonte oficial `process-content/releases.json`, o `process.json` da revisão e extensões, sem alterá-las.

### Contrato e reprodução

- `scripts/generate_official.py` usa `adapter.adapt`, classificação de artefatos, correções editoriais e `activity_focus` do core Python para validar a fonte inteira e projetar dados de autoria, sem imagens Base64, blocos históricos nem credenciais. Inclui extensão RACI, ganhos e orientações de habilitadores, métodos, guias (Markdown fonte), FLSA, relevância e classificação de operações.
- `npm run prepare:official` gera o pacote de consumo em `public/official/` a partir do checkout do Living Studio; `npm test` e `npm run build` preparam a fonte automaticamente. Em checkout isolado da homologação, o pacote gerado acompanha o Site. Não manter cópia derivada no repositório principal.
- Versão do contrato, processo, revisão, hashes SHA-256 por arquivo de origem e hash do pacote verificado pelo adaptador TypeScript estático. A interface `OfficialRepository` permite substituir a porta de leitura por API futura. Um manifesto inconsistente ou arquivo adulterado falha fechado; o exemplo fictício permanece disponível.
- O BPMN oficial (23 nós, 24 conexões) é referência visual. O fluxo da minuta é diferente e inicia sem transições entre subatividades; não inferimos fluxo a partir de ordenação, artefatos ou do BPMN macro. Relações formais macro podem ser propostas no inspetor, mas não reescrevem o BPMN automaticamente.

### Propriedades

- Inspeção das 32 atividades com aplicabilidade, referências contextuais, orientações em blocos de origem, RACI (A e nota editáveis; R/R* da projeção canônica, não fabricamos C/I), vínculos de artefatos, direção informacional, ocorrências, operações, condições e responsabilidades, ganhos de habilitadores, guias e contextos Jira/FLSA.
- Fichas de catálogo de papéis, artefatos, habilitadores e seus métodos, guias e técnicas (incluindo texto Markdown) e entidades de gestão de fluxo. Campos de referência estrutural do catálogo FLSA ficam protegidos; vínculos de contexto são editáveis. Jataí: ganho e orientação do processo permanecem separados, por referência ao bloco original.
- Minuta mantém somente alterações editoriais sobre o pacote de origem, identidade/revisão/hash, hierarquia e fluxo de trabalho experimental; undo/redo, diff, salvar local e exportar/importar. Rejeita revisão divergente, referências inválidas e exclusão de registros oficiais sem resolução de dependências. Não materializa um pacote normativo, nem altera fontes, vigência, workflow Jira ou core.
- Limites: catálogo e registros oficiais existentes editáveis no recorte descrito; criação de definições completas de novas entidades, C/I não formalizados, materialização bidirecional, recálculo Python de RACI após edição, edição integral de regras/workflows, prévia canônica e autorização/persistência compartilhada ficam para incrementos próprios. Posições e fluxos da minuta não reconstroem o BPMN original. Validação das alterações é experimental, não aprovação normativa.

### Evidências

- 22 testes Node aprovados: regressão anterior (15) e 7 adicionais para integridade de manifesto, 32 inspetores e catálogos, alteração/undo/redo, round-trip, RACI, artefatos, guia, FLSA, rejeição de referências e bases inválidas, defesa de exclusão oficial e adaptador estático.
- Fonte real passou no adaptador Python do repositório; typecheck e build Vite aprovados. Chromium confirmou carregamento, edição de A na RACI e recuperação após recarga, edição de ganho Jataí, catálogo, ficha do guia e renderização BPMN com 23 nós/24 arestas. Regressão completa e matriz mobile/teclado não verificadas localmente.

## Cadastros e associações — incremento do PR 204

- Aba **Catálogos** disponível também para processos novos: cadastrar, editar e consultar onde cada habilitador, papel, artefato e guia está associado. Fichas oficiais permanecem editáveis por revisão, mas a exclusão é protegida.
- Macroatividades e atividades têm associações por ID estável, com descrição contextual independente do cadastro. Habilitadores usam o ganho específico; orientação do processo continua no bloco de origem. Jataí e IA-assisted são projetados das referências efetivamente registradas, sem inventar ganhos.
- Artefatos preservam direção, ocorrências, operações, condições e responsabilidades. Papéis necessários na RACI ou nas operações não podem ser desassociados antes de resolver os vínculos correspondentes. A projeção R/R* oficial permanece referência até a materialização canônica.
- O campo opcional `catalogs` da minuta experimental /3 contém novos registros e listas de associações editadas (sobreposição explícita por atividade e categoria). Minutas anteriores sem esse campo continuam válidas; seus edits são usados como base quando não há sobreposição. Os JSONs oficiais não são reescritos. Os campos de criação de registros novos são simplificados (nome, descrição, conteúdo complementar); materialização normativa e persistência compartilhada ainda são futuras.
- 26 testes Node aprovados, incluindo projeção das associações oficiais nas 32 atividades, CRUD dos quatro tipos, round-trip, undo/redo, novo processo, integridade de referências, RACI e compatibilidade com minutas anteriores. Build TypeScript/Vite aprovado. Teste no navegador: cadastro, associação e validação de habilitador em D.2.
