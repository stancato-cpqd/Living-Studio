# Design Doc — Arquitetura e critérios técnicos

> Exemplo fictício de documentação como código.

## Contexto
Implementar as histórias ST-001 e ST-002 do épico EP-001.

## Abordagem proposta
Separar a contextualização das transações da apresentação da explicação do alerta.

```text
Transação -> Contextualização -> Alerta -> Explicação
```

## Contrato ilustrativo
```json
{
  "alertId": "example",
  "context": {},
  "explanation": "Motivo do alerta"
}
```

## Verificação
| Dimensão | Evidência esperada |
| --- | --- |
| Implementação | Revisão de código |
| Integração | Testes automatizados |
| Aceite | Critérios das histórias |

## Fluxo de processamento

```mermaid
flowchart LR
    A[Transação] --> B[Contextualização]
    B --> C[Alerta]
    C --> D[Explicação]
```

## Revisão do documento

```mermaid
sequenceDiagram
    actor H as Arquiteto
    participant IA as Agente IA
    participant R as Repositório
    H->>IA: Solicita análise
    IA->>R: Consulta contexto
    R-->>IA: Código e requisitos
    IA-->>H: Design Doc
    H->>R: Aprova documento
```
