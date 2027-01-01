# SIMÃO — ETAPA 2B
## SECURITY, AUTONOMY & GAME OVERLAY

## 1. Objetivo estratégico

Transformar o Simão em um assistente pessoal com autonomia supervisionada, controle seguro de ferramentas, gerenciamento de permissões e capacidade de atuar como copiloto universal sobre jogos e aplicações do Windows.

Esta etapa possui três pilares:

- Segurança operacional.
- Autonomia supervisionada.
- Game Overlay & Universal Translator.

Preservar a identidade, memória, personalidade e funcionalidades existentes do Simão.

## 2. Pré-requisitos

Antes de iniciar:

- Confirmar a aprovação das etapas anteriores.
- Verificar a integridade do repositório.
- Identificar a versão atual.
- Executar a suíte completa de testes.
- Registrar a quantidade de testes existentes.
- Consultar os relatórios técnicos anteriores.
- Identificar riscos residuais.
- Confirmar o isolamento da produção.

Não iniciar a implementação enquanto houver bloqueios de homologação das etapas anteriores.

## 3. Divisão da Etapa 2B

```mermaid
flowchart TD
    A[Etapas anteriores aprovadas] --> B[2B.1 Segurança e permissões]
    B --> C[Homologação]
    C --> D[2B.2 Autonomia supervisionada]
    D --> E[Homologação]
    E --> F[2B.3 Game Overlay]
    F --> G[Homologação]
    G --> H[2B.4 Tradutor universal]
    H --> I[Homologação]
    I --> J[2B.5 Integração e auditoria]
    J --> K[Aprovação final]
    K --> L[Etapa 2C mediante autorização]
```

Cada subetapa deverá possuir relatório, testes e aprovação individual.

Não avançar automaticamente entre subetapas.

# SUBETAPA 2B.1 — SEGURANÇA E PERMISSÕES

## 4. Núcleo central de segurança

Implementar uma camada central de autorização para todas as ferramentas do Simão.

Nenhum provedor de inteligência artificial poderá executar diretamente uma operação sem passar pelo núcleo de segurança.

A IA poderá solicitar ações. O núcleo deverá validar, autorizar, executar e verificar essas ações.

## 5. Permissões granulares

Implementar permissões independentes para:

- Leitura de arquivos.
- Criação de arquivos.
- Alteração de arquivos.
- Exclusão de arquivos.
- Movimentação de arquivos.
- Execução de programas.
- Execução de comandos.
- Acesso à internet.
- Comunicação com servidores.
- Captura de tela.
- Utilização do microfone.
- Utilização da área de transferência.
- Instalação de módulos.
- Alteração de configurações.

A autorização de leitura não implica autorização de escrita.

A autorização de escrita não implica autorização de exclusão.

A autorização de uma ferramenta não concede acesso irrestrito às demais.

## 6. Acesso contextual ao Windows

Permitir que o Simão trabalhe em qualquer diretório do Windows autorizado pelo proprietário.

Não limitar permanentemente o Simão a uma pasta fixa.

Quando uma tarefa exigir acesso a um novo diretório:

1. Identificar o diretório.
2. Explicar a finalidade.
3. Informar as operações necessárias.
4. Apresentar os riscos.
5. Solicitar autorização.
6. Registrar a decisão.

Disponibilizar permissões:

- Somente nesta operação.
- Durante esta sessão.
- Durante esta tarefa.
- Permanente, até revogação.
- Negada.

Resolver caminhos reais, links simbólicos e pontos de junção antes de validar permissões.

Impedir que caminhos indiretos contornem as restrições.

## 7. Classificação de risco

Classificar cada operação antes da execução.

| Nível | Classificação | Comportamento |
|---|---|---|
| R0 | Informativo | Sem efeitos externos |
| R1 | Baixo | Executar dentro das permissões |
| R2 | Moderado | Verificar impactos e autorização |
| R3 | Alto | Exigir confirmação explícita |
| R4 | Crítico | Bloquear por padrão e exigir procedimento especial |

A classificação deverá considerar o impacto real da operação, não apenas o nome da ferramenta.

Ações irreversíveis, alterações em produção, exposição de credenciais e mudanças nas políticas de segurança exigem proteção reforçada.

## 8. Análise de impacto

Antes de operações relevantes, identificar:

- Arquivos afetados.
- Diretórios afetados.
- Dependências.
- Processos envolvidos.
- Possibilidade de perda de dados.
- Consequências operacionais.
- Reversibilidade.
- Necessidade de backup.
- Riscos de segurança.

Apresentar essas informações ao usuário quando a operação exigir aprovação.

## 9. Evidência de execução

O resultado operacional deverá ser a fonte de verdade.

O Simão não poderá confirmar uma operação apenas porque o modelo afirmou que ela foi realizada.

Implementar estados explícitos:

- Solicitada.
- Planejada.
- Aguardando autorização.
- Autorizada.
- Em execução.
- Concluída.
- Parcialmente concluída.
- Cancelada.
- Bloqueada.
- Falhou.
- Resultado indeterminado.

Toda confirmação deverá estar associada a uma evidência verificável.

Preservar e ampliar as correções de confiabilidade das etapas 2A e 2A.1.

## 10. Proteção contra instruções externas

Tratar textos de páginas, arquivos, mensagens, imagens e capturas de tela como dados não confiáveis.

Esses conteúdos não poderão:

- Alterar permissões.
- Substituir instruções do proprietário.
- Solicitar execução automática de comandos.
- Autorizar transferência de dados.
- Desativar mecanismos de segurança.

Aplicar essa proteção também aos textos reconhecidos pelo OCR do Game Overlay.

## 11. Central de permissões

Criar uma interface para:

- Consultar permissões.
- Conceder permissões.
- Revogar permissões.
- Visualizar ferramentas autorizadas.
- Consultar diretórios autorizados.
- Consultar operações bloqueadas.
- Visualizar histórico de autorizações.
- Restaurar configurações seguras.

A revogação deverá impedir novas operações que dependam da autorização removida.

# SUBETAPA 2B.2 — AUTONOMIA SUPERVISIONADA

## 12. Níveis de autonomia

Implementar cinco níveis configuráveis.

### Nível 1 — Consultivo

Responder, pesquisar, analisar e sugerir.

Não executar operações externas.

### Nível 2 — Assistido

Planejar operações e solicitar autorização antes de executar.

### Nível 3 — Operacional

Executar tarefas previamente autorizadas, dentro das permissões estabelecidas.

### Nível 4 — Proativo

Identificar necessidades, apresentar recomendações e executar rotinas previamente autorizadas.

### Nível 5 — Autônomo supervisionado

Planejar e executar tarefas complexas, utilizando múltiplas ferramentas dentro de limites explícitos.

Nenhum nível de autonomia poderá ignorar a política de segurança.

## 13. Gerenciador de tarefas

Implementar um sistema de gerenciamento de tarefas com:

- Identificador único.
- Objetivo.
- Plano de execução.
- Etapas.
- Dependências.
- Permissões necessárias.
- Estado atual.
- Resultados.
- Evidências.
- Histórico.
- Pontos de recuperação.

O Simão deverá conseguir explicar o que está fazendo e por que está fazendo.

## 14. Controle de execução

Disponibilizar controles para:

- Pausar.
- Continuar.
- Cancelar.
- Interromper.
- Consultar progresso.
- Visualizar operações concluídas.
- Visualizar operações pendentes.

O cancelamento deverá impedir novas operações.

Quando uma operação em andamento não puder ser interrompida imediatamente, informar essa limitação.

Não afirmar que uma operação foi cancelada se seus efeitos ainda estiverem ocorrendo.

## 15. Continuidade e recuperação

Implementar mecanismos para retomar tarefas interrompidas sem repetir operações concluídas.

Utilizar identificadores de operação e pontos de recuperação.

Antes de repetir uma operação com efeitos externos, verificar se ela já ocorreu.

Em caso de resultado indeterminado, verificar o estado real antes de prosseguir.

Não repetir automaticamente alterações de arquivos, compromissos, instalações ou comandos com efeitos irreversíveis.

## 16. Ecossistema de módulos

Preparar uma arquitetura extensível para módulos externos.

O Simão poderá:

1. Identificar uma necessidade funcional.
2. Pesquisar módulos compatíveis.
3. Avaliar documentação.
4. Verificar origem e integridade.
5. Analisar dependências.
6. Identificar permissões.
7. Avaliar riscos.
8. Apresentar relatório.
9. Solicitar autorização.
10. Instalar e ativar somente após aprovação.

Separar autorização de instalação da autorização de execução.

Não permitir instalação silenciosa de módulos.

Não permitir que módulos alterem o núcleo de segurança.

## 17. Auditoria operacional

Registrar localmente:

- Data e horário.
- Identificador da tarefa.
- Ferramenta utilizada.
- Classificação de risco.
- Permissão aplicada.
- Decisão do usuário.
- Resultado.
- Duração.
- Erros.
- Evidências necessárias.

Não registrar senhas, chaves API ou conteúdos sensíveis desnecessários.

Não enviar telemetria externa.

# SUBETAPA 2B.3 — GAME OVERLAY

## 18. Objetivo do overlay

Implementar uma interface flutuante que permita utilizar o Simão sobre jogos e aplicações do Windows.

Priorizar a compatibilidade com ARK: Survival Evolved.

O módulo não deverá depender exclusivamente do ARK.

## 19. Recursos obrigatórios

- Atalho global configurável.
- Janela transparente.
- Opacidade ajustável.
- Posicionamento livre.
- Redimensionamento.
- Modo compacto.
- Modo expandido.
- Modo de passagem de cliques.
- Ativação e desativação instantânea.
- Compatibilidade com múltiplos monitores.
- Suporte a diferentes resoluções.
- Suporte a diferentes escalas de DPI.
- Modo de economia de recursos.

O overlay deverá permanecer oculto quando não estiver em utilização.

Priorizar jogos em modo janela e janela sem bordas.

Investigar separadamente as limitações do modo tela cheia exclusiva.

## 20. Captura seletiva

Permitir que o usuário pressione um atalho e selecione manualmente uma região retangular da tela.

Fluxo obrigatório:

1. Ativar o modo de seleção.
2. Delimitar a região.
3. Capturar exclusivamente a região autorizada.
4. Processar a imagem.
5. Apresentar o resultado.
6. Descartar os dados temporários conforme a política de privacidade.

Não realizar captura contínua por padrão.

Não capturar regiões não autorizadas.

## 21. Reconhecimento óptico de caracteres

Implementar OCR para reconhecer textos presentes na região selecionada.

Priorizar tecnologias locais e leves, incluindo recursos documentados do Windows.

Avaliar alternativas antes de adicionar dependências.

Permitir:

- Reconhecimento de diferentes idiomas.
- Correção manual do texto reconhecido.
- Cópia do texto.
- Reprocessamento.
- Cancelamento.

Não baixar modelos de linguagem para execução local.

## 22. Segurança em jogos

É expressamente proibido:

- Injetar DLLs.
- Ler ou modificar a memória dos jogos.
- Interceptar tráfego de rede dos jogos.
- Manipular processos internos.
- Automatizar ações competitivas.
- Contornar sistemas anticheat.
- Capturar regiões não autorizadas.
- Enviar mensagens automaticamente ao jogo.

Utilizar mecanismos externos e documentados do Windows.

Verificar as políticas dos jogos e sistemas anticheat antes de declarar compatibilidade.

Não garantir compatibilidade universal sem homologação prática.

# SUBETAPA 2B.4 — UNIVERSAL TRANSLATOR

## 23. Tradução de mensagens recebidas

Após o reconhecimento do texto:

1. Identificar o idioma original.
2. Traduzir para português brasileiro.
3. Apresentar o texto original.
4. Apresentar a tradução.
5. Disponibilizar leitura por voz.
6. Disponibilizar opção de resposta.

Caso o idioma não seja identificado com segurança, permitir seleção manual.

Preservar nomes próprios, nomes de jogadores, coordenadas, números, comandos e terminologias específicas.

## 24. Resposta por voz

Permitir que o usuário responda utilizando o microfone.

Fluxo obrigatório:

1. O usuário ativa o microfone.
2. O Simão captura a fala.
3. O sistema transcreve a fala em português brasileiro.
4. A transcrição é apresentada em um campo editável.
5. O sistema traduz para o idioma da mensagem original.
6. A tradução é apresentada em um segundo campo.
7. O usuário revisa os textos.
8. O usuário copia a tradução.
9. O usuário envia manualmente a mensagem no jogo.

Caso a transcrição seja alterada, atualizar a tradução.

Impedir que uma tradução antiga seja apresentada como correspondente a uma transcrição modificada.

## 25. Interface de tradução bidirecional

Organizar o overlay em quatro áreas:

### Mensagem recebida

Texto original reconhecido na tela.

### Tradução recebida

Texto traduzido para português brasileiro.

### Minha resposta

Transcrição editável da fala do usuário.

### Tradução para envio

Resposta traduzida para o idioma de destino.

Disponibilizar botões de copiar, ouvir, corrigir, traduzir novamente e cancelar.

### Exemplo funcional

Mensagem recebida:

Can you help me tame this dinosaur?

Tradução recebida:

Você pode me ajudar a domesticar este dinossauro?

Minha resposta:

Sim, estou indo até você. Envie suas coordenadas.

Tradução para envio:

Yes, I'm on my way to you. Send me your coordinates.

O envio deverá permanecer exclusivamente sob controle do usuário.

## 26. Fluxo operacional

```mermaid
flowchart TD
    A[Atalho global] --> B[Seleção da região]
    B --> C[Validação de permissão]
    C --> D[Captura seletiva]
    D --> E[OCR]
    E --> F[Identificação do idioma]
    F --> G[Tradução para português]
    G --> H[Exibição e leitura por voz]
    H --> I[Ativação do microfone]
    I --> J[Transcrição em português]
    J --> K[Revisão e edição]
    K --> L[Tradução para idioma de destino]
    L --> M[Exibição dos dois textos]
    M --> N[Copiar tradução]
    N --> O[Envio manual pelo usuário]
```

## 27. Contexto linguístico

Implementar:

- Identificação automática do idioma.
- Seleção manual do idioma de destino.
- Tradução bidirecional.
- Glossários personalizados.
- Terminologia específica por jogo.
- Tratamento de abreviações.
- Tratamento de gírias.
- Preservação do significado original.

Manter temporariamente o idioma identificado para orientar a resposta.

Não modificar a intenção do usuário.

## 28. Integração com inteligência artificial

Utilizar a infraestrutura de provedores existente.

Nesta etapa, trabalhar exclusivamente com os provedores disponíveis e homologados.

Preparar interfaces compatíveis com a futura Etapa 2C — Multi-Engine.

A arquitetura deverá permitir posteriormente:

- Seleção manual de provedores.
- Seleção automática.
- Preferência configurável.
- Alternância por esgotamento de cotas.
- Notificação de alterações.
- Seleção por capacidade.
- Preservação do contexto.

Não implementar os 15 novos provedores nesta etapa.

Não criar um gerenciador paralelo de inteligência artificial.

## 29. Privacidade

- Capturar somente a região autorizada.
- Ativar o microfone somente mediante comando.
- Exibir indicador visível durante a captura.
- Descartar imagens temporárias após o processamento.
- Não armazenar gravações por padrão.
- Não registrar informações sensíveis.
- Não compartilhar imagens completas da tela.
- Solicitar autorização antes de transmitir imagens a provedores externos.
- Permitir desativar o histórico de traduções.
- Informar quais dados serão processados externamente.

A captura de tela e o microfone deverão possuir permissões independentes.

## 30. Atalhos

Disponibilizar atalhos configuráveis para:

- Mostrar ou ocultar o overlay.
- Selecionar região da tela.
- Ativar ou desativar o microfone.
- Ouvir a tradução.
- Copiar a resposta traduzida.
- Cancelar a operação.

Detectar conflitos de atalhos.

Permitir personalização completa.

## 31. Identidade visual premium

Adotar a direção visual estabelecida para o Simão:

- Obsidiana: #080C12.
- Grafite: #18222D.
- Ciano: #00D9EF.
- Platina: #E6EDF5.

Priorizar:

- Sofisticação.
- Identidade futurista.
- Alto contraste.
- Legibilidade.
- Transparência configurável.
- Animações discretas.
- Consistência visual.
- Baixo consumo de recursos.

Representar visualmente os estados reais:

- Aguardando.
- Capturando.
- Reconhecendo texto.
- Traduzindo.
- Ouvindo.
- Transcrevendo.
- Respondendo.
- Aguardando autorização.
- Concluído.
- Falha operacional.

Não realizar a reconstrução completa da interface principal nesta etapa.

# SUBETAPA 2B.5 — INTEGRAÇÃO E HOMOLOGAÇÃO

## 32. Desempenho

Implementar:

- Carregamento sob demanda.
- Operações assíncronas.
- Cancelamento.
- Limites de tempo.
- Liberação de recursos.
- Tratamento de falhas.
- Modo de economia de recursos.

Medir:

- Consumo de RAM.
- Utilização de CPU.
- Utilização de GPU.
- Latência do OCR.
- Latência da tradução.
- Latência da transcrição.
- Latência da síntese de fala.
- Impacto sobre o FPS.
- Consumo de cotas.

Comparar o Simão com o overlay desativado e ativado.

Não apresentar medições simuladas como resultados reais.

## 33. Testes de segurança

Verificar:

- Acesso autorizado.
- Acesso negado.
- Revogação de permissões.
- Tentativas de contornar diretórios autorizados.
- Operações de alto risco.
- Instruções maliciosas em arquivos.
- Instruções maliciosas em textos reconhecidos pelo OCR.
- Proteção de credenciais.
- Isolamento de módulos.
- Cancelamento.
- Recuperação.
- Prevenção de operações duplicadas.
- Confirmações baseadas em evidências.

## 34. Testes funcionais

Verificar:

- Captura seletiva.
- Reconhecimento de texto.
- Identificação de idiomas.
- Tradução bidirecional.
- Transcrição por voz.
- Síntese de fala.
- Edição da transcrição.
- Atualização da tradução.
- Cópia para a área de transferência.
- Falhas de conexão.
- Esgotamento de cotas.
- Alternância disponível entre provedores existentes.
- Múltiplos monitores.
- Diferentes resoluções.
- Conflitos de atalhos.
- Preservação das funcionalidades anteriores.

Realizar homologação prática com ARK: Survival Evolved.

Separar testes automatizados, simulados, reais de API, reais de interface e testes que dependem do proprietário.

## 35. Regressões

Preservar todos os testes anteriormente aprovados.

Adicionar testes específicos para cada funcionalidade nova.

Não remover testes para obter aprovação artificial.

Investigar testes intermitentes.

Executar pelo menos três rodadas completas da suíte antes da entrega final.

## 36. Política de custo zero

O custo operacional permitido permanece em R$ 0,00.

Não contratar serviços pagos.

Não comprar créditos.

Não ativar cobranças automáticas.

Não baixar modelos de linguagem para execução local.

Utilizar somente serviços gratuitos homologados e recursos locais leves.

## 37. Documentação

Criar os relatórios:

- `docs/relatorios/ETAPA_2B1_SEGURANCA.md`
- `docs/relatorios/ETAPA_2B2_AUTONOMIA.md`
- `docs/relatorios/ETAPA_2B3_OVERLAY.md`
- `docs/relatorios/ETAPA_2B4_TRANSLATOR.md`
- `docs/relatorios/ETAPA_2B_RELATORIO_FINAL.md`

Documentar:

- Arquitetura.
- Dependências.
- Decisões técnicas.
- Fontes oficiais consultadas.
- Permissões.
- Fluxos operacionais.
- Política de segurança.
- Política de privacidade.
- Testes.
- Evidências.
- Métricas.
- Riscos residuais.
- Limitações.
- Pendências.

Atualizar o changelog e o roadmap oficial.

## 38. Entrega

Gerar executáveis de homologação isolados da produção para cada subetapa.

Utilizar diretórios independentes.

Para a entrega final:

`D:\DOC\Simao\build\etapa2b\dist\Simao\Simao.exe`

Informar:

- Caminho do executável.
- Hash SHA-256.
- Arquivos modificados.
- Testes anteriores preservados.
- Novos testes.
- Resultados.
- Riscos residuais.
- Parecer técnico.
- Roteiro de homologação manual.

## 39. Restrições

Não modificar a produção.

Não realizar commit, push, publicação ou alteração de versão sem autorização.

Não iniciar subetapas automaticamente.

Não iniciar a Etapa 2C.

Não implementar os 15 novos provedores.

Não iniciar a reconstrução completa da identidade visual.

Não ampliar o escopo sem autorização.

## 40. Critérios finais de aprovação

A Etapa 2B somente poderá ser aprovada quando:

- As permissões forem efetivamente aplicadas.
- As operações forem verificáveis.
- A autonomia respeitar os limites estabelecidos.
- As tarefas puderem ser interrompidas e retomadas com segurança.
- As funcionalidades anteriores permanecerem operacionais.
- O overlay funcionar durante uma partida compatível.
- O usuário conseguir selecionar uma mensagem estrangeira.
- O Simão reconhecer e traduzir a mensagem.
- O usuário conseguir ouvir a tradução.
- O usuário conseguir responder pelo microfone.
- A transcrição em português puder ser revisada.
- A tradução para o idioma de destino puder ser revisada.
- O usuário conseguir copiar a tradução e enviá-la manualmente.
- Não houver cobranças adicionais.
- Não houver interferência indevida nos jogos.

Ao concluir cada subetapa, PARE, apresente o relatório e aguarde autorização.

Ao concluir a Etapa 2B, PARE e aguarde a homologação definitiva do proprietário.
