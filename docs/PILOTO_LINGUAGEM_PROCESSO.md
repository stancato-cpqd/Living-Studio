# Piloto editorial de Desenvolver Software

Proposta para revisão na [issue #133](https://github.com/stancato-cpqd/Living-Studio/issues/133), com amostras da [versão vigente 26.12.16](../process-content/26.12.16/process.json). As propostas abaixo são exemplos para os responsáveis pelo processo avaliarem antes da revisão integral.

## Amostras para revisão

| Trecho na fonte | Antes | Proposta | O que conferir |
| --- | --- | --- | --- |
| A.1 · nome | Contextualizar a entrega de valor | Situar a entrega de valor | Mantém a ação de situar um épico ou item independente no contexto das fontes existentes. |
| D.2 · resultado esperado | Condicional à necessidade de explorar alternativas. Criar registro Solução apenas no Discovery estruturado vinculado a Iniciativa; criar hipóteses, fluxos/protótipos e riscos quando pertinentes; alternativas podem ficar no item. | Explore alternativas quando necessário. Crie o registro Solução apenas no Discovery estruturado vinculado a uma Iniciativa. Quando fizer sentido para a análise, crie hipóteses, fluxos/protótipos e riscos. As alternativas podem ficar no item. | A exploração depende da necessidade. A criação de Solução é restrita ao Discovery estruturado vinculado a uma Iniciativa. Mantém “fluxos/protótipos” para preservar a relação prevista na fonte. |
| Descobrir Solução · critério de conclusão `SEC-02-B0063` | Solução justificada; hipóteses críticas avaliadas ou incertezas registradas. | A solução tem justificativa. As hipóteses críticas foram avaliadas ou as incertezas foram registradas. | A justificativa é exigida. A avaliação das hipóteses e o registro das incertezas continuam alternativas. |
| Fluxo do processo · orientação sobre verificações antecipadas | Integração, regressão e verificações sistêmicas devem ser antecipadas quando viável. | Comece a integração, a regressão e as verificações sistêmicas mais cedo quando for viável. | A orientação continua condicionada à viabilidade e abrange os três tipos de trabalho. |
| R.4 · resultado esperado | GF avalia parecer de qualidade, escopo, riscos técnicos/segurança, gates, critérios e exceções; registra decisão/bloqueio, atualiza decisão em nova avaliação; não aceita riscos além da autoridade. | O Gestor de Fluxo / Coordenador (GF) avalia o parecer de qualidade, o escopo, os riscos técnicos e de segurança, os gates, os critérios e as exceções. Registra a decisão ou o bloqueio e atualiza a decisão quando faz uma nova avaliação. Só pode aceitar riscos dentro dos limites da sua autoridade. | Mantém o papel responsável, os insumos da avaliação, o registro, a reavaliação e o limite de autoridade. |
| Glossário · Release | Release — Conjunto integrado, identificável e versionado de artefatos de software disponibilizado após validação e atendimento dos controles aplicáveis. Pode reunir entregas de diferentes soluções. | Uma release reúne artefatos de software em um conjunto integrado, com identificação e versão próprias. É disponibilizada após a validação e o atendimento dos controles aplicáveis. Pode incluir entregas de diferentes soluções. | Mantém o termo técnico, as condições de disponibilização e a possibilidade de reunir entregas de soluções distintas. |

## Padrão proposto

- Use um verbo e o objeto do trabalho nos nomes de atividades. Preserve os sete nomes de macroatividades e confira se cada sugestão de nome continua distinguindo a atividade das demais.
- Na descrição, explique o propósito. Na aplicabilidade, diga em que situação a atividade ou operação se aplica. Nos critérios de conclusão, descreva o que deve ser possível verificar. Nas orientações, dê uma ação. Nas responsabilidades, identifique quem age e o que faz.
- Troque construções formais por linguagem corrente quando o sentido for equivalente. Use “quando necessário” para necessidade, “quando fizer sentido para a análise” para pertinência e “quando for viável” para viabilidade. Preserve termos consolidados, como *release*, *gate* e *Discovery estruturado*, com apoio do glossário.
- Divida frases que misturam condições, ações e resultados. Preserve a relação entre eles, incluindo quantificadores, alternativas, exceções, autoridade, registros e evidências. Leve ambiguidades da fonte aos responsáveis antes de resolvê-las na redação.
- Confira a informação no contexto de leitura. Remova uma repetição somente se a condição, a regra ou a referência continuar acessível no ponto em que a pessoa precisa dela.

## Validação e cobertura

1. Validar as amostras com os responsáveis pela definição do processo. Na revisão de cada trecho, conferir quem age, em que condição, o que é obrigatório ou opcional, o que registra e como se verifica o resultado. Registrar eventuais mudanças de regra para decisão explícita.
2. Com o padrão aprovado, inventariar os textos ativos da revisão então vigente. Registrar versão, superfície, ID ou âncora, proposta, condição preservada e motivo para manter ou adiar um termo. Incluir nomes, descrições, aplicabilidade, critérios, orientações, responsabilidades, papéis, artefatos, habilitadores, diretrizes, guias, técnicas, glossário, interface e narrações. As seis amostras acima são a cobertura deste piloto.
3. Incorporar os exemplos e a checagem editorial às skills de autoria e revisão após o aceite do padrão. Para mudanças na fonte formal, seguir a [política de versões](../process-content/README.md#publicação-multiversão). O [perfil de correções de leitura](../process-content/README.md#correções-editoriais-de-leitura) se limita a notas de apresentação. Conferir o texto nas projeções geradas e preservar as referências exatas das jornadas.

A revisão de textos sobre habilitadores será coordenada com [#103](https://github.com/stancato-cpqd/Living-Studio/issues/103) e [#130](https://github.com/stancato-cpqd/Living-Studio/issues/130). A apresentação contextual de termos do glossário é acompanhada na [#129](https://github.com/stancato-cpqd/Living-Studio/issues/129).
