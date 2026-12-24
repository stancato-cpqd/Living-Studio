## O que é BDD
Behavior-Driven Development promove colaboração sobre comportamento esperado antes e durante a construção. Gherkin é uma forma de expressar exemplos; não é obrigatório automatizar todos os cenários nem escrever tudo em Gherkin.

## Conversa antes do cenário
Analista, implementador e QA discutem regras, exemplos e exceções de uma história. Use linguagem do negócio. Defina critérios observáveis e explore casos negativos. A preparação dos casos e condições específicas ocorre conforme a validação do item, enquanto critérios e estratégia são trabalhados antes.

## Gherkin
- **Dado**: contexto conhecido.
- **Quando**: ação ou evento relevante.
- **Então**: resultado observável.
- **E** / **Mas**: complementos do mesmo tipo de passo.

```gherkin
# language: pt
Funcionalidade: Consultar solicitação
  Cenário: Usuário autorizado consulta sua solicitação
    Dado que Ana possui uma solicitação ativa
    Quando Ana consulta a solicitação
    Então o status atual é apresentado

  Cenário: Usuário sem permissão consulta solicitação
    Dado que Bruno não tem permissão sobre a solicitação
    Quando Bruno tenta consultá-la
    Então o acesso é negado
    E os dados da solicitação não são apresentados
```

Prefira um comportamento por cenário, dados relevantes e resultados verificáveis; evite detalhes de clique e seletor de interface. Use esquema de cenário para variações de dados que representam a mesma regra. Convenções textuais e linguagem devem ser compatíveis com a ferramenta real.

## Rastreabilidade e IA
Relacione exemplos a critérios e casos de teste; revise cobertura e mantenha automação sustentável. A IA pode sugerir exemplos e cenários negativos, mas a equipe confirma requisitos e evidências de execução.
