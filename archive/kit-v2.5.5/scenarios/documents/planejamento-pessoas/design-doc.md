# Design Doc — Mapa semanal

Exemplo fictício. Não representa arquitetura existente do CPQD.

## Decisão
Calcular `max(0, horas_planejadas - capacidade_disponivel)` em serviço determinístico. O cliente apresenta os resultados e nunca grava alocações nesta funcionalidade.

## Fluxo
```mermaid
flowchart LR
 A[Consulta semanal] --> B[Validar permissao]
 B --> C[Calcular capacidade]
 C --> D[Exibir conflitos]
```

## Contratos e testes
| Caso | Resultado esperado |
|---|---|
| 48 h / 40 h | 8 h de sobrecarga |
| 32 h / 40 h | Sem sobrecarga |
| Sem permissão | Consulta negada |

## Segurança
Validar acesso no servidor, não incluir dados pessoais em logs de teste. O exemplo utiliza somente dados sintéticos.
