# Create — protótipo CE-01 / CE-02 (recorte de fluxo, #127)

Aplicação experimental React + TypeScript / Vite, isolada do build público. Rodar com Node 22.18+ ou 24:

```sh
npm ci
npm test
npm run build
npm run dev
```

A fixture fictícia de manutenção de bicicletas é um exemplo reduzido criado para o formato experimental deste protótipo, não o pacote normativo da #189. Não há escrita no Git ou no core pela interface. Os dados ficam em memória; exporte antes de fechar/recarregar. JSONs normativos não são aceitos. A importação valida estritamente formato, propriedades, IDs, limites e referências. O formato experimental /1 é migrado para /2 com lista de transições vazia (nenhuma relação inferida). CSS provisório a alinhar com design system e frontend da #181 antes da integração.

## Operações

CE-01: minuta vazia, exemplo, seleção por árvore/canvas, editar nome/descrição, criar macros/atividades, desfazer/refazer, listar mudanças, validar estrutura experimental, importar/exportar.

CE-02 (recorte): visões independentes Estrutura e Fluxo. O grafo usa React Flow (@xyflow/react, dependência fixada), nós arrastáveis com zoom/pan e setas explícitas; clique em Conectar atividades e escolha origem/destino, arraste da saída para a entrada, ou use o formulário de transição. Selecione uma seta ou a listagem lateral para editar origem, destino, tipo e condição ou remover. O tipo sem condição, condicional (texto obrigatório) ou Senão (alternativa) tem distinção visual; ciclos entre atividades são permitidos. IDs de transições estáveis, alterações, remoção e histórico; a posição no canvas é visual, transitória e não altera a semântica. Não se permite auto-loop, mais de uma seta na mesma direção para o mesmo par ou mais de um Senão por origem no protótipo. Alertas: Senão sem condição alternativa, saída sem condição combinada com demais saídas. Não representa lógica de execução de paralelismo ou avaliação automática de condições.

Catálogos, RACI, validação canônica Python, publicação e governança não estão implementados. A minuta não é um pacote publicável.

## Evidência local

- 9 testes automatizados: operações originais, round trip /2, migração /1, referências inválidas/duplicadas, condições, alternativas, ciclos, edição, remoção, histórico e avisos.
- Typecheck e build Vite aprovados (aviso de bundler sobre diretiva use client da biblioteca, sem falha).
- Chromium: 7 nós e 9 transições iniciais renderizados; criação por seleção de origem/destino; arraste entre handles abriu formulário com extremos corretos; condição criada e editada, conexão removida e restaurada por desfazer; aviso de ambiguidade; temas claro/escuro. Layout estreito observado com abas e retorno ao canvas após salvar; matriz mobile/teclado e regressão geral ainda pendentes.
