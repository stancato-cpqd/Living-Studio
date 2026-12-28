## TDD
Redija um teste técnico para comportamento ou unidade, observe falha pela razão esperada, implemente o mínimo para passar e refatore mantendo a suíte verde. Ciclos pequenos ajudam a explicitar contratos e design.

## ATDD
Discuta critérios e exemplos de aceitação entre negócio, desenvolvimento e QA, antes de implementar. Expresse casos verificáveis e automatize quando custo, estabilidade e valor justificarem. BDD pode ajudar a comunicar comportamento, mas não é sinônimo de ATDD ou TDD.

## Estratégia de automação
Equilibre testes unitários, de integração, API e de interface conforme riscos e arquitetura. Evite duplicar toda a cobertura em E2E. Defina massa, ambiente, oráculos, estabilidade e execução na esteira; monitore falhas intermitentes.

## Exemplo
Um serviço deve negar consulta sem permissão. No TDD, teste a regra de autorização isoladamente. No ATDD, valide o comportamento integrado a partir do critério acordado. Um teste de contrato complementa o cenário sem repetir todos os passos da interface.

IA pode propor testes e refatorações; execute a suíte e analise as falhas reais antes de aceitar código.
