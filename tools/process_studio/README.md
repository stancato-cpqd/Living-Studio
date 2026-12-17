# Process Studio

O módulo exibirá a definição formal de processos. Quando houver formato aprovado, sua integração entra no mesmo orquestrador de build das jornadas. O módulo deve ler seus próprios conteúdos e gerar páginas em um namespace de saída `processes/`. Hoje esse namespace é reservado no plano de integração.

## Integração do conteúdo

1. Definir o JSON versionado de processos e validar o manifesto e as referências na fronteira do módulo. Tratar a identidade da definição e sua versão separadamente da versão do formato. Manter a leitura dos formatos que forem publicados.
2. Renderizar hierarquia de subprocessos e atividades, fluxos, transições, papéis, artefatos, entradas, saídas, indicadores, políticas e glossário a partir da definição. A interface recebe os dados validados e reutiliza o [Design System e o tema](../../design-system/README.md).
3. Resolver personagens, cenários e demais referências visuais pelos manifestos da biblioteca compartilhada com versão explícita. Um papel pode referenciar vários personagens. Resolver a identidade visual fora do conteúdo formal mantém estáveis as responsabilidades do processo.
4. Resolver links para jornadas pelo ID do catálogo publicado. Prever vínculos opcionais a uma versão exata de processo e, quando aplicável, a IDs de atividades ou subprocessos. A relação poderá ser mantida como metadado de integração sem migrar o contrato de replay. Validar vínculos e versões sem depender deles para reproduzir uma jornada.
5. Quando houver conteúdo verificável, revisar a ativação da rota de Processos e a navegação para Jornadas e Configurações Gerais. Preservar o redirecionamento da raiz, URLs legadas e preferências armazenadas. Testar links em publicação com prefixo, referências ausentes, versões anteriores e navegação de ida e volta.

O mapa editorial da skill Process Designer continua ligado ao roteiro e ao handoff de autoria. O contrato de processos, o parser, o catálogo formal, a renderização e as skills de validação semântica são entregas futuras. Consulte o [ADR 003](../../docs/ADR-003-PLATAFORMA.md).
