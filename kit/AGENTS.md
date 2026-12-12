# AGENTS.md — Living Studio v2.5.5 (vigente)

Leia START_HERE.md, docs/EXPERIENCE_PRESERVATION.md e docs/EXPERIENCE_LOCK.md antes de editar. Este arquivo substitui todas as instruções históricas. O pacote anterior é arquivo histórico e não deve ser colocado na árvore ativa do agente. Preserve o que funciona: reutilize, integre, depois refatore apenas quando necessário, com evidência de paridade. Não trate o HTML compilado como fonte de código. Não declare o protótipo como produto pronto para produção.

## Autoridades e limites
- Contratos JSON e reducer definem semântica; runtime de referência e HTMLs congelados definem comportamento/experiência; registro confiável define perfis. O handoff vigente define o escopo. Em conflito real, documente e resolva explicitamente; não invente uma regra nem selecione uma versão antiga.
- Conteúdo, domínio, relógio, projeções, apresentação, assets, armazenamento e autoria separados. O log ordenado de eventos é a autoridade de estado, não o Kanban. Nenhum código específico de Antifraude, CPQD ou comercial no núcleo. Preserve IDs e semântica do cursor inclusivo.
- Preserve as autoridades humanas em AI-Assisted; o simulador não opera Jira, CRM, agentes ou outros sistemas reais. Cenários são fictícios. Voice System, Learning, Practice, Learning Analytics e administração avançada não entram nesta entrega.
- Não alterar schemas, defaults, perfis registrados ou golden references para acomodar implementação incompleta. Evolução de contrato exige versão explícita, migração, testes de compatibilidade e ADR. Não adicionar dependências externas ou API de IA para criar/reproduzir jornadas.
- Não executar HTML/JS de autores. Validar antes de persistir ou trocar estado; perfis e assets vêm do registro confiável. Segurança e durabilidade são gates, não opcionais. Serviço atual é loopback de referência, não servidor público.

## Trabalho incremental
1. Inspecionar repositório, registrar stack, preservar branch/commit e dados existentes, executar `python tools/verify_frozen.py` e baseline. Manter referência original em diretório imutável de QA; não apagar arquivos sem inventário.
2. Fazer rodar a referência (biblioteca, importação, três jornadas, Workflow Studio, autoria), fechar gates reproduzíveis. Reportar bloqueios e separar resultados controlados de nativos.
3. Propor arquitetura mínima no stack existente, mapeando cada módulo e identificando mudanças necessárias. Integrar de ponta a ponta sem reescrever o reducer, relógio ou design por padrão. Preservar contratos e comportamento. Usar ADR para mudanças relevantes.
4. Após cada incremento, rodar regressão estrutural/semântica, testes de conformidade por evento/frame e comparação visual/interaction conforme critérios. Manter evidência antes/depois. Se quebrar, corrigir ou reverter, sem redefinir o esperado.
5. Fechar gates técnicos de produção, preparar instruções de execução, backup/restauração, compatibilidade e rollback. Entregar relatório por gate com comandos, versões, saídas, evidência, falhas e ressalvas. Não ocultar pendências. Pedir decisão do usuário só se houver divergência perceptível ou decisão de produto/arquitetura material.

## Experience Lock (obrigatório)
Preservar experiência visual, temporal e sonora; não simplificar ou redesenhar por conveniência. Executar G13–G16 no código candidato a cada incremento que possa afetar a experiência. Não recapturar goldens nem alterar tolerâncias para passar. Nenhuma mudança perceptível intencional sem aceite explícito e ADR; falha exige corrigir ou reverter. Seguir docs/EXPERIENCE_LOCK.md.
