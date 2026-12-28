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
