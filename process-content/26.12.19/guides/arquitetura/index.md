## Qual representação escolher
- C4: contexto e containers para explicar limites, pessoas e serviços; detalhe componentes quando necessário.
- ADR: contexto, alternativas, decisão, consequências e estado. Registre decisões significativas, não cada escolha trivial.
- Design Doc: problema técnico, proposta, alternativas, interfaces, dados, dependências, segurança, operação e estratégia de validação conforme aplicabilidade.

## Como trabalhar
Consulte a arquitetura existente e explore componentes de Jataí que possam ser reaproveitados no contexto da solução. Revise requisitos funcionais e não funcionais, capacidade, observabilidade, segurança, licenças e impacto de implantação. Use diagramas de sequência e deploy quando esclarecem interações. Registre decisões e vínculos aos itens sem duplicar artefatos.

## Exemplo
Uma integração exige autenticação: o C4 identifica serviço consumidor/provedor; o ADR registra a escolha de mecanismo e alternativas; o Design Doc descreve contratos, falhas, testes e observabilidade. A equipe valida se precisa de novo setup ou se a capacidade já existe.

## IA-assisted
Peça diagramas ou alternativas com contexto autorizado. Verifique interfaces e dependências no código real. Não aceite bibliotecas, requisitos ou decisões sugeridos sem revisão.
