# Linked Issues — v1.1

Componente de projeção de relacionamentos. Não cria tickets ou eventos, nem altera o reducer. IDs e status provêm exclusivamente do estado no cursor atual.

- FL3: soluções da iniciativa (hipótese, status, experimentos) e referências aos épicos filhos. Soluções não ocupam colunas; épicos continuam tendo um único card próprio em FL2.
- FL2: referência à iniciativa pai, itens FL1 filhos e progresso de fechamento (fechados / total de itens FL1). Não mede esforço.
- FL1: referência ao épico pai e defeitos vinculados, abertos ou resolvidos. Defeitos não ocupam colunas independentes nem alteram o WIP.
- Compacto: contagem por categoria; clique alterna para resumido. Resumido (padrão): ID e status. Expandido: acrescenta título/hipótese. Os modos são controles globais do quadro, não conteúdo do roteiro.
- Cada vínculo abre detalhes clicáveis, com controles de teclado nativos. Soluções exibem experimentos; defeitos exibem evidência de resolução e link de retorno ao pai. Referências a issues abrem o mesmo detalhe utilizado pelo card próprio.
- Cores: solução em validação azul, rejeitada neutra, validada verde; filho em andamento lavanda, fechado verde; defeito aberto rosa/vermelho, resolvido verde. Status sempre textual, não depende exclusivamente da cor.
- Card tem altura variável calculada pelo número de vínculos e modo. O relógio virtual interpola altura, posição dos vizinhos, cor de vínculo alterado, entrada escalonada e progresso do épico. Pausa e seek preservam o estado temporal. Movimento reduzido chega imediatamente ao destino.
- Colunas de 152 px mínimos, com rolagem horizontal quando necessário. A expansão é manual nesta referência; não há mudança automática de modo durante a narrativa. Saídas individuais e transições entre modos podem ser aprofundadas no Codex. O renderer agrupa eventos por quadro, como na v1.0.

## Integração
A projeção `linked(state, issue)` em `runtime/src/app.js` lê `state.solutions`, `state.issues` e `state.defects`. O estado de solução usa `draft`, `validated`, `rejected`; não inventar estados adicionais. A relação entre solução e épico é via iniciativa (não há vínculo direto SOL→EP no contrato atual). Não adicionar dados redundantes ao roteiro. A apresentação de PRD vinculado diretamente a uma solução depende de extensão futura do modelo, não inferir associação inexistente.
