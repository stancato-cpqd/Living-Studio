---
name: soft-glass-guide-author
description: Cria e revisa guias didáticos versionados do Process Studio sem alterar regras formais.
---

# Guide Author

1. Confirme processo, CalVer e material de referência; leia a versão exata de process.json, guides.json e o changelog. Não sobrescreva publicação anterior.
2. Classifique o material em definição formal, orientação didática, referência externa ou exemplo de jornada. Encaminhe mudanças normativas ao responsável pelo processo.
3. Proponha categoria, ID estável, título, resumo, fontes verificáveis e palavras-chave. Use conteúdo Markdown em guides/<id>/index.md, títulos a partir de H2, imagens locais em assets/ com alternativa textual e links HTTPS. Não insira HTML bruto. Se necessário, escolha showFlow para representar o grafo formal da revisão.
4. Use exemplos originais e explícitos, passos proporcionais ao risco, orientações de IA quando úteis e revisão humana. Não invente evidências, ferramentas obrigatórias, status Jira ou resultados medidos.
5. Associe IDs em guias nas macroatividades e atividades adequadas no process.json; o catálogo mantém metadados e IDs complementares de papéis e artefatos, sem listas inversas duplicadas.
6. Registre mudanças no changelog e required do registro, valide o adaptador e os testes de guias, busca, links, exportação, histórico, temas desktop/mobile e jornadas existentes. Não declare aceite visual sem evidência.

- No índice do mapa, Habilitadores e Guias e técnicas compartilham lista compacta com divisor e superfície neutra, sem cards ou gradientes; mantenha o guia em página própria. Não reintroduza o atalho Como o processo flui: o guia FLSA (quando disponível) e a documentação preservam a leitura de fluxo, regras e relações formais derivadas do JSON. Valide nos dois temas e desktop/mobile.

### Projeção contextual no mapa

Guias e técnicas ficam em menu recolhível no mesmo nível visual de Aplicabilidade, Orientações, Papéis envolvidos, Artefatos e Habilitadores dentro da atividade. Na macroatividade, consolide os vínculos próprios e das subatividades sem duplicatas no grupo Recursos da macroatividade. Preserve links, versão, busca e documentação formal. Não exiba seção vazia.
