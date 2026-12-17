# Process Studio

O módulo exibirá a definição formal de processos no mesmo site estático das jornadas. O namespace de saída previsto é `processes/`.

## Validar uma minuta local

O adaptador usa o formato de origem `schema_version: "1.0.0"` empregado na minuta v0.12. A versão do processo, o estado editorial e os IDs são preservados. O CLI recebe o caminho do JSON e escreve o resultado em stdout.

```sh
python -m tools.process_studio.adapter /caminho/para/processo.json
python -m tools.process_studio.adapter /caminho/para/processo.json --model
python -m unittest tools.process_studio.test_adapter
```

Por padrão, a saída é um relatório com a cobertura, os vínculos verificados e o SHA-256 da origem. `--model` emite o modelo de leitura local, com os blocos alcançáveis desde a abertura e as seções, incluindo as células das tabelas. O histórico é verificado na origem. Ele fica fora da projeção, junto com os apontadores para blocos substituídos. A projeção mantém os IDs de destino dos links internos e inclui imagens referenciadas por blocos ativos após conferir tamanho e hash.

O modelo inclui conteúdo da origem e deve receber o mesmo tratamento de acesso que a minuta. O adaptador roda sob demanda, separado do build do site. A validação confere estrutura e consistência das referências. A aprovação normativa e a fidelidade visual dependem das respectivas revisões.

## Integração do conteúdo

1. Integrar o modelo de leitura ao build compartilhado após aprovação do formato e do conteúdo publicável. Tratar separadamente a identidade do processo, sua versão e a versão do formato. Manter a leitura dos formatos publicados.
2. Renderizar a hierarquia, os fluxos informacionais, os papéis, os artefatos, as entradas, as saídas, os indicadores, as políticas e o glossário com o [Design System e o tema](../../design-system/README.md). Os modos estruturados preservados pelo adaptador orientam a resolução das referências. A definição de transições e a apresentação do mapa exigem dados próprios.
3. Resolver personagens, cenários e demais referências visuais pelos manifestos da biblioteca compartilhada com versão explícita. Um papel pode referenciar vários personagens. Resolver a identidade visual fora do conteúdo formal mantém estáveis as responsabilidades do processo.
4. Resolver links para jornadas pelo ID do catálogo publicado. Prever vínculos opcionais a uma versão exata de processo e, quando aplicável, a IDs de atividades ou subprocessos. A relação poderá ser mantida como metadado de integração sem migrar o contrato de replay. Validar vínculos e versões sem depender deles para reproduzir uma jornada.
5. Quando houver conteúdo verificável, revisar a ativação da rota de Processos e a navegação para Jornadas e Configurações Gerais. Preservar o redirecionamento da raiz, URLs legadas e preferências armazenadas. Testar links em publicação com prefixo, referências ausentes, versões anteriores e navegação de ida e volta.

O mapa editorial da skill Process Designer continua ligado ao roteiro e ao handoff de autoria. Consulte o [ADR 003](../../docs/ADR-003-PLATAFORMA.md).
