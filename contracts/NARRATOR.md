# Narrador — contrato 1.2

Extensão opt-in do 1.1, mesmo envelope e schemaVersion. Beat `kind: narration` não tem `speaker`; `kind: dialogue` (ou ausência de kind) exige falante válido. Mantém id, chapter, text, throughEvent e dimensões de processo/cena. O compilador preserva a tupla de beats com speaker nulo e transporta beatKinds; o frame continua reproduzível pelo mesmo relógio. Não cria ator, evento, aviso ou métrica. Os eventos continuam atribuídos aos atores originais. A faixa é um modo visual do componente de fala, sem avatar ou âncora. O histórico identifica Narrador; controles e timing existentes continuam válidos. Voz audível fora do escopo (#36).

Pacote visual /1 permanece compatível; uma imagem exclusiva de narração pode não ter âncoras, mas diálogos ancorados continuam exigindo a do falante. Não alterar contratos/v1.
