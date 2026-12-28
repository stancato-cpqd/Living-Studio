# Create — protótipo CE-01 (#127)

Aplicação experimental React + TypeScript / Vite, isolada do build público. Rodar com Node 22.18+ ou 24:

```sh
npm ci
npm test
npm run build
npm run dev
```

A fixture fictícia de manutenção de bicicletas é um exemplo reduzido criado para o formato experimental deste protótipo, não o pacote normativo da #189. Não há nenhuma escrita no Git ou no core pela interface. Os dados ficam em memória; exporte antes de fechar/recarregar. Importação só aceita o formato experimental e rejeita propriedades desconhecidas, IDs repetidos e limites excedidos. JSONs normativos não são aceitos. A árvore e as linhas do canvas representam hierarquia, não fluxo. O CSS é provisório e os tokens precisam ser alinhados ao design system e ao frontend da #181 antes da integração.

CE-01: criar uma minuta vazia, carregar exemplo, selecionar elementos pela árvore ou canvas, editar nome/descrição, criar macros/atividades, desfazer/refazer, listar mudanças, validar estrutura experimental, importar/exportar. O formato não é publicável. Transições, relações, catálogos, RACI, validação canônica Python, publicação e governança não estão implementados. 

Testes locais: cinco casos automatizados de modelo, checagem TS e build Vite aprovados. Browser Chromium desktop: edição, seleção refletida, desfazer/refazer, criação de macroatividade/atividade, validação e tema escuro. Layout responsivo com abas; homologação mobile e teclado completos pendentes. CI geral do repositório não executada localmente.
