# SIMÃO — ETAPA 2D
## VISUAL EXPERIENCE — Evolução da identidade visual e sensorial

### 1. Objetivo

Realizar uma transformação completa da experiência visual e sonora do Simão, consolidando sua identidade como assistente pessoal de inteligência artificial para Windows.

O Simão deverá abandonar a aparência de mascote convencional e assumir uma identidade felina adulta, séria, minimalista, sofisticada e tecnologicamente avançada.

A interface deverá transmitir inteligência, precisão, segurança, elegância e personalidade.

Não se trata apenas de alterar cores ou substituir imagens. Esta etapa deverá reconstruir a experiência de interação com o Simão, preservando integralmente suas capacidades operacionais.

### 2. Pré-requisitos obrigatórios

Antes de iniciar:

- Confirmar a conclusão e aprovação das etapas anteriores, incluindo 2A.2, 2B e 2C.
- Ler a documentação oficial do projeto.
- Analisar a arquitetura gráfica existente.
- Identificar todas as funcionalidades homologadas.
- Registrar o estado atual da aplicação.
- Executar a suíte completa de testes.
- Registrar métricas de desempenho antes das alterações.
- Identificar riscos de regressão.
- Apresentar o planejamento técnico ao proprietário.

Não iniciar a implementação sem autorização expressa.

### 3. Diretrizes fundamentais

- Custo operacional de R$ 0,00.
- Arquitetura modular.
- Separação entre interface e núcleo operacional.
- Preservação das funcionalidades existentes.
- Baixo consumo de CPU, GPU e memória RAM.
- Compatibilidade com monitores OLED.
- Compatibilidade com diferentes resoluções.
- Ausência de dependências pagas.
- Funcionamento visual independente da disponibilidade dos provedores de IA.
- Versionamento e auditoria obrigatórios.
- Nenhuma alteração de produção sem autorização.

### 4. Referência artística oficial

Utilizar obrigatoriamente a imagem disponibilizada pelo proprietário no seguinte caminho:

```text
%USERPROFILE%\Pictures\Pantera geométrica em grafite sobre preto.png
```

Esta imagem representa a referência artística oficial para a transformação visual do Simão.

#### 4.1. Procedimento obrigatório

- Verificar a existência do arquivo no caminho informado.
- Confirmar que o arquivo é uma imagem válida.
- Analisar visualmente a imagem antes de iniciar a prototipagem.
- Identificar sua geometria, simetria, expressão, tonalidades, iluminação e elementos tecnológicos.
- Preservar integralmente o arquivo original.
- Registrar o hash SHA-256 da imagem de referência.
- Criar uma cópia dentro do diretório de recursos do projeto.
- Organizar os recursos gráficos derivados em uma estrutura modular.
- Utilizar caminhos relativos ou recursos incorporados à aplicação.
- Garantir que o executável distribuído não dependa do arquivo localizado na pasta pessoal do proprietário.

Não enviar a imagem para serviços externos sem autorização.

Caso o arquivo não seja encontrado ou esteja corrompido, interromper a prototipagem e solicitar ao proprietário a localização correta.

Não substituir a referência por imagens alternativas sem autorização.

### 5. Nova identidade visual do Simão

Construir o novo personagem respeitando a referência artística fornecida.

Características obrigatórias:

- Felino adulto inspirado em uma pantera negra.
- Cabeça frontal.
- Simetria facial.
- Expressão séria, serena e imponente.
- Traços geométricos.
- Acabamento fosco.
- Cinza-escuro extremamente próximo ao preto.
- Circuitos tecnológicos discretos nas laterais.
- Cruz central na testa, conforme a referência.
- Olhos com iluminação independente e animação dinâmica de cores.
- Ausência de características infantis ou caricatas.
- Estética minimalista e sofisticada.

O personagem deverá transmitir seriedade sem apresentar uma expressão excessivamente agressiva.

Não transformar o Simão em um robô humanoide, personagem infantil ou mascote genérico.

Preservar sua identidade felina.

### 6. Paleta visual

Utilizar inicialmente a seguinte paleta:

| Elemento | Cor | HEX |
|---|---|---|
| Fundo principal OLED | Preto absoluto | #000000 |
| Superfícies secundárias | Obsidiana | #080C12 |
| Estrutura do felino | Grafite escuro | #171717 |
| Detalhes geométricos | Cinza carvão | #292929 |
| Painéis | Grafite azulado | #18222D |
| Destaques tecnológicos | Ciano | #00D9EF |
| Texto principal | Platina | #E6EDF5 |
| Texto secundário | Cinza neutro | #9299A3 |

A aparência predominante deverá permanecer escura e monocromática.

O personagem deverá aproximar-se visualmente do preto, mantendo contraste suficiente para preservar seus detalhes geométricos.

Utilizar cores vibrantes somente em elementos funcionais, indicadores de atividade e informações relevantes.

As cores propostas poderão ser refinadas mediante aprovação do proprietário.

### 7. Construção do personagem digital

Construir o personagem utilizando elementos gráficos independentes.

Separar, quando tecnicamente viável:

- Estrutura facial.
- Olho esquerdo.
- Olho direito.
- Pálpebras.
- Circuitos laterais.
- Cruz central.
- Sombras.
- Reflexos.
- Camadas de iluminação.

Priorizar recursos vetoriais ou composição gráfica por camadas.

Preservar a qualidade visual em diferentes resoluções.

Não utilizar exclusivamente uma imagem estática com filtros de cor sobre toda a superfície.

A iluminação dos olhos deverá funcionar de maneira independente do restante do rosto.

O personagem deverá permanecer reconhecível mesmo com todas as animações desativadas.

### 8. Sistema de animação dos olhos

**REQUISITO PRIORITÁRIO E OBRIGATÓRIO.**

Os olhos serão o principal elemento de comunicação visual do Simão.

Implementar um sistema de iluminação dinâmica, com transições suaves de cores, intensidade e luminosidade.

#### 8.1. Estados visuais propostos

| Estado operacional | Cor dos olhos | Comportamento |
|---|---|---|
| Repouso | Grafite | Iluminação mínima |
| Inicialização | Branco platina | Acendimento progressivo |
| Ouvindo | Ciano | Pulsação suave |
| Processando | Violeta | Transição gradual |
| Raciocinando | Violeta profundo | Pulsação lenta |
| Falando | Azul-ciano | Intensidade sincronizada com áudio |
| Executando | Verde | Pulsação controlada |
| Aguardando autorização | Âmbar | Pulsação discreta |
| Operação concluída | Verde suave | Iluminação breve |
| Alternando provedor | Azul | Transição temporária |
| Falha operacional | Vermelho | Sinalização controlada |
| Sem conexão | Cinza-azulado | Iluminação reduzida |
| Microfone desativado | Grafite | Sem reação à voz |
| Desligamento | Grafite | Redução progressiva da luz |

As cores representam uma proposta inicial. Apresentar o resultado ao proprietário antes da homologação definitiva.

#### 8.2. Regras de animação

- Utilizar transições suaves entre cores.
- Evitar flashes intensos.
- Evitar efeitos excessivamente rápidos.
- Evitar ciclos aleatórios de cores durante a operação normal.
- Permitir ajuste da intensidade luminosa.
- Permitir ajuste da velocidade das transições.
- Permitir personalização das cores.
- Permitir desativação das animações.
- Disponibilizar pré-visualização nas configurações.
- Preservar a expressão séria do personagem.
- Manter sincronização entre os olhos, salvo efeitos específicos aprovados.

As animações deverão representar eventos reais do sistema.

Nunca apresentar um estado de execução, escuta ou conclusão que não corresponda à atividade efetiva do Simão.

### 9. Reatividade à voz

Integrar o personagem ao sistema de áudio existente.

Durante a escuta, os olhos deverão reagir suavemente à intensidade da voz capturada.

Durante a fala, a iluminação deverá acompanhar a amplitude do áudio efetivamente reproduzido.

Implementar suavização dos sinais para evitar oscilações bruscas.

Não criar uma segunda captura de microfone exclusivamente para animações.

Utilizar os eventos e dados do sistema de áudio existente, respeitando as permissões homologadas.

Não armazenar gravações adicionais.

A animação deverá cessar imediatamente após o encerramento efetivo da captura ou reprodução de áudio.

### 10. Animações complementares

Avaliar a implementação de:

- Movimento discreto das pálpebras.
- Piscar natural.
- Iluminação progressiva dos circuitos.
- Transições de sombras.
- Animação de inicialização.
- Animação de encerramento.
- Efeitos discretos de reconhecimento de comandos.
- Transições entre estados operacionais.

Os circuitos laterais poderão receber iluminação secundária, mas não deverão competir visualmente com os olhos.

A cruz deverá permanecer integrada à identidade visual, sem efeitos excessivos.

Não utilizar animações decorativas que prejudiquem o desempenho ou descaracterizem a seriedade do personagem.

### 11. Reconstrução da interface principal

Transformar a janela principal em uma central de comando pessoal.

Organizar a interface para disponibilizar:

- Personagem digital do Simão.
- Estado operacional atual.
- Conversa por texto.
- Conversa por voz.
- Histórico.
- Agenda.
- Memória.
- Ferramentas.
- Provedores de inteligência artificial.
- Tarefas em execução.
- Permissões.
- Notificações.
- Configurações.
- Game Overlay.
- Tradutor universal.
- Informações de desempenho.

Priorizar uma interface limpa, com informações organizadas por contexto.

Não apresentar todos os painéis simultaneamente.

Utilizar navegação consistente, tipografia legível, ícones padronizados e hierarquia visual clara.

Evitar excesso de bordas, efeitos neon, informações redundantes e elementos decorativos.

A qualidade visual deverá ser perceptível sem comprometer a simplicidade de utilização.

### 12. Modos de apresentação

Implementar três modos de utilização.

#### 12.1. Modo central de comando

Interface principal completa, destinada ao gerenciamento das funcionalidades do Simão.

#### 12.2. Modo compacto

Interface flutuante reduzida, contendo:

- Personagem.
- Estado operacional.
- Controle do microfone.
- Acesso rápido à conversa.
- Notificações essenciais.
- Botão para expandir.

Permitir posicionamento livre e configuração de opacidade.

#### 12.3. Modo imersivo

Interface expandida, opcionalmente em tela cheia.

Priorizar:

- Fundo preto absoluto.
- Personagem em destaque.
- Animações dos olhos.
- Informações contextuais.
- Controles discretos.
- Ocultação de elementos desnecessários.

Permitir saída imediata do modo imersivo.

### 13. Painel de inteligência artificial

Integrar visualmente o gerenciador de provedores desenvolvido na Etapa 2C.

Apresentar, quando os dados estiverem disponíveis:

- Provedor ativo.
- Modelo utilizado.
- Provedor preferencial.
- Provedores disponíveis.
- Capacidades dos modelos.
- Cotas conhecidas.
- Consumo registrado.
- Previsão de renovação de cotas, quando verificável.
- Latência.
- Estado da conexão.
- Histórico de alternância.
- Motivo da alternância.

Não inventar métricas ou cotas indisponíveis.

Não criar um segundo gerenciador de provedores.

### 14. Central de tarefas e autonomia

Integrar visualmente os recursos de autonomia supervisionada desenvolvidos na Etapa 2B.

Apresentar:

- Identificador da tarefa.
- Objetivo.
- Estado atual.
- Etapa em execução.
- Operações concluídas.
- Operações pendentes.
- Autorizações necessárias.
- Falhas.
- Resultado final.
- Controles de pausa, retomada e cancelamento, quando suportados.

Preparar a estrutura visual para futuras integrações com múltiplos agentes.

Não implementar funcionalidades de multiagentes nesta etapa caso ainda não existam no núcleo homologado.

### 15. Integração com Game Overlay

Aplicar a nova identidade visual ao Game Overlay e ao Tradutor Universal.

Preservar integralmente:

- Captura seletiva.
- OCR.
- Tradução bidirecional.
- Transcrição.
- Síntese de voz.
- Atalhos configuráveis.
- Passagem de cliques.
- Opacidade.
- Redimensionamento.
- Múltiplos monitores.
- Permissões.
- Restrições de segurança.
- Compatibilidade previamente homologada.

Utilizar uma versão reduzida do personagem quando apropriado.

Priorizar o desempenho durante partidas.

Não introduzir mecanismos de injeção ou manipulação de processos dos jogos.

### 16. Identidade sonora

Desenvolver uma identidade sonora própria, discreta e consistente.

Avaliar sons para:

- Inicialização.
- Ativação da escuta.
- Encerramento da escuta.
- Solicitação de autorização.
- Conclusão de tarefa.
- Falha operacional.
- Notificação importante.
- Desligamento.

Utilizar sons originais ou recursos com licenciamento compatível e gratuito.

Disponibilizar:

- Controle de volume.
- Desativação individual.
- Modo silencioso.
- Pré-visualização.
- Controle independente da voz do assistente.

Não reproduzir sons desnecessários durante conversas ou partidas.

### 17. Otimização para monitores OLED

Implementar um modo específico para monitores OLED.

Recursos obrigatórios:

- Fundo preto absoluto.
- Redução de elementos luminosos estáticos.
- Escurecimento após inatividade.
- Intensidade configurável dos olhos.
- Ocultação automática de elementos não utilizados.
- Deslocamento discreto de elementos persistentes, quando apropriado.
- Modo de repouso visual.
- Suspensão de animações desnecessárias.

Essas medidas deverão reduzir a exposição prolongada a elementos estáticos brilhantes, sem prometer eliminar completamente o risco de burn-in.

### 18. Acessibilidade e personalização

Implementar:

- Ajuste do tamanho dos textos.
- Ajuste da escala da interface.
- Navegação por teclado.
- Indicadores textuais dos estados.
- Ajuste de contraste.
- Modo de movimento reduzido.
- Desativação das animações.
- Personalização das cores dos olhos.
- Ajuste da intensidade luminosa.
- Restauração das configurações visuais padrão.

Não utilizar exclusivamente cores para comunicar informações críticas.

### 19. Arquitetura técnica

Analisar a tecnologia gráfica existente antes de selecionar novas dependências.

Comparar:

- Compatibilidade com a arquitetura atual.
- Consumo de recursos.
- Qualidade de renderização.
- Suporte a transparência.
- Suporte a animações.
- Compatibilidade com DPI.
- Distribuição como executável Windows.
- Licenciamento.
- Manutenção futura.

Priorizar a reutilização da tecnologia existente quando atender aos requisitos.

Não migrar toda a aplicação para outra tecnologia sem apresentar justificativa técnica, análise de riscos e solicitação de autorização.

#### Arquitetura conceitual

```mermaid
flowchart TD
    A[Núcleo operacional do Simão] --> B[Eventos operacionais]
    B --> C[Gerenciador de estados]
    C --> D[Camada de apresentação]
    D --> E[Personagem felino]
    D --> F[Interface]
    D --> G[Identidade sonora]
    E --> H[Animação dos olhos]
    E --> I[Circuitos e iluminação]
    F --> J[Central de comando]
    F --> K[Game Overlay]
    F --> L[Modo compacto e imersivo]
    G --> M[Efeitos sonoros]
```

A interface deverá consumir eventos do núcleo operacional.

Não permitir que animações controlem diretamente ferramentas, permissões ou operações sensíveis.

### 20. Gerenciamento de estados

Implementar uma fonte central de estados visuais.

O gerenciador deverá:

- Receber eventos reais.
- Identificar a operação ativa.
- Resolver conflitos entre estados simultâneos.
- Aplicar prioridades.
- Atualizar o personagem.
- Atualizar os indicadores textuais.
- Controlar efeitos sonoros.
- Encerrar estados após conclusão, falha ou cancelamento.

Documentar as prioridades dos estados.

Solicitações de autorização, falhas críticas e indicadores de privacidade não poderão ser ocultados por animações decorativas.

Impedir que o personagem permaneça indefinidamente em um estado incorreto.

Não apresentar processos internos de raciocínio como se estivessem sendo diretamente observados. Utilizar apenas estados operacionais verificáveis.

### 21. Desempenho

Implementar:

- Renderização sob demanda.
- Limitação configurável de FPS das animações.
- Suspensão de animações em janelas ocultas.
- Carregamento tardio de recursos.
- Reutilização de elementos gráficos.
- Liberação adequada de memória.
- Operações assíncronas.
- Modo de economia de recursos.

Disponibilizar inicialmente três perfis:

| Perfil | Finalidade |
|---|---|
| Econômico | Consumo mínimo de recursos |
| Equilibrado | Utilização cotidiana |
| Imersivo | Experiência visual completa |

Medir e comparar com a versão homologada da Etapa 2C:

- RAM em repouso e atividade.
- CPU em repouso e atividade.
- GPU em repouso e atividade.
- Tempo de inicialização.
- Tempo de resposta da interface.
- Fluidez das animações.
- Impacto sobre o FPS dos jogos.
- Estabilidade durante utilização prolongada.

Definir limites de desempenho com base nas medições reais e submetê-los à aprovação do proprietário.

Não ocultar regressões de desempenho.

### 22. Segurança e privacidade

Preservar integralmente as políticas estabelecidas na Etapa 2B.

A reconstrução visual não deverá:

- Ampliar permissões.
- Contornar autorizações.
- Ativar dispositivos indevidamente.
- Ocultar indicadores de captura.
- Expor chaves de API.
- Registrar dados sensíveis.
- Executar ferramentas automaticamente.
- Alterar políticas de autonomia.
- Enviar informações adicionais aos provedores.

O personagem e suas animações deverão funcionar localmente, sem consumir cotas de inteligência artificial.

### 23. Subetapas de implementação

#### ETAPA 2D.1 — Identidade e prototipagem

- Localizar a imagem no caminho oficial informado.
- Validar a integridade do arquivo.
- Preservar a imagem original.
- Analisar a referência artística.
- Criar propostas visuais fiéis à direção artística.
- Construir protótipos do personagem.
- Definir paleta, tipografia e componentes.
- Demonstrar os estados dos olhos.
- Apresentar alternativas técnicas.
- Registrar decisões.
- Apresentar evidências visuais ao proprietário.

**PARE e aguarde a aprovação visual do proprietário.**

#### ETAPA 2D.2 — Personagem e animações

- Implementar o personagem aprovado.
- Construir as camadas gráficas.
- Implementar animações coloridas dos olhos.
- Integrar eventos operacionais.
- Implementar reatividade à voz.
- Implementar personalização.
- Testar transições e desempenho.
- Verificar a independência do arquivo original externo.

**PARE e aguarde autorização.**

#### ETAPA 2D.3 — Reconstrução da interface

- Implementar a central de comando.
- Reconstruir navegação e painéis.
- Integrar configurações.
- Implementar os modos compacto e imersivo.
- Integrar visualmente as funcionalidades existentes.
- Aplicar recursos de acessibilidade.

**PARE e aguarde autorização.**

#### ETAPA 2D.4 — Experiência sensorial e otimização

- Implementar identidade sonora.
- Integrar o Game Overlay.
- Implementar otimizações OLED.
- Implementar perfis de desempenho.
- Realizar testes de consumo de recursos.
- Corrigir problemas identificados.

**PARE e aguarde autorização.**

#### ETAPA 2D.5 — Integração e homologação final

- Executar testes completos.
- Realizar testes reais da interface.
- Validar todos os estados operacionais.
- Verificar funcionalidades anteriores.
- Gerar executável isolado.
- Produzir documentação e evidências.
- Apresentar relatório técnico.

**PARE e aguarde a homologação final do proprietário.**

### 24. Fluxo de aprovação

```mermaid
flowchart TD
    A[Etapas anteriores homologadas] --> B[Autorização da 2D]
    B --> C[2D.1 Identidade e prototipagem]
    C --> D{Aprovado?}
    D -->|Não| C
    D -->|Sim| E[2D.2 Personagem e animações]
    E --> F{Aprovado?}
    F -->|Não| E
    F -->|Sim| G[2D.3 Reconstrução da interface]
    G --> H{Aprovado?}
    H -->|Não| G
    H -->|Sim| I[2D.4 Experiência e otimização]
    I --> J{Aprovado?}
    J -->|Não| I
    J -->|Sim| K[2D.5 Homologação final]
    K --> L{Aprovação do proprietário?}
    L -->|Não| M[Corrigir pendências]
    M --> K
    L -->|Sim| N[Etapa 2D homologada]
```

Nenhuma aprovação poderá ser presumida.

A ausência de resposta do proprietário não representa autorização.

### 25. Testes obrigatórios

Preservar todos os testes anteriormente aprovados.

Adicionar testes para:

- Validação do arquivo de referência.
- Integridade dos recursos gráficos.
- Funcionamento sem acesso ao caminho original da imagem.
- Inicialização e encerramento.
- Renderização do personagem.
- Alteração de cores dos olhos.
- Transições de estados.
- Sincronização com áudio.
- Conflitos entre estados.
- Cancelamento de operações.
- Falhas de conexão.
- Alternância de provedores.
- Solicitações de autorização.
- Microfone desativado.
- Persistência das configurações.
- Modo compacto.
- Modo imersivo.
- Modo econômico.
- Modo OLED.
- Múltiplos monitores.
- Diferentes resoluções.
- Escalas de DPI.
- Navegação por teclado.
- Game Overlay.
- Tradutor universal.
- Preservação da memória e agenda.
- Preservação das ferramentas.
- Preservação das permissões.
- Consumo de recursos.
- Estabilidade prolongada.

Executar pelo menos três rodadas completas da suíte automatizada.

Realizar testes no executável de homologação.

Distinguir claramente:

- Testes automatizados.
- Testes simulados.
- Testes reais de interface.
- Testes com provedores reais.
- Testes manuais dependentes do proprietário.

Executar autonomamente todos os testes tecnicamente possíveis e autorizados.

Não transferir ao proprietário testes que possam ser realizados pelo ambiente de desenvolvimento.

Não declarar homologadas funcionalidades que não foram efetivamente testadas.

### 26. Documentação e auditoria

Criar documentação contendo:

- Arquitetura visual.
- Sistema de componentes.
- Identidade artística.
- Origem da imagem de referência.
- Hash da imagem original.
- Estrutura dos recursos gráficos.
- Paleta de cores.
- Máquina de estados.
- Sistema de animação.
- Integração de áudio.
- Dependências.
- Licenciamento dos recursos.
- Decisões técnicas.
- Métricas de desempenho.
- Resultados dos testes.
- Evidências visuais.
- Limitações conhecidas.
- Riscos residuais.
- Procedimento de reversão.
- Roteiro de homologação.

Atualizar o changelog e o roadmap, sem publicar uma nova versão antes da autorização.

Gerar relatório em:

```text
docs/relatorios/ETAPA_2D_RELATORIO.md
```

Manter relatórios intermediários para cada subetapa.

### 27. Entrega

Gerar um executável de homologação isolado, preferencialmente em:

```text
D:\DOC\Simao\build\etapa2d\dist\Simao\Simao.exe
```

Confirmar o caminho efetivamente utilizado.

Utilizar dados de homologação separados dos dados de produção.

Apresentar:

- Caminho do executável.
- Hash SHA-256.
- Arquivos modificados.
- Dependências adicionadas.
- Testes executados.
- Resultados.
- Comparação de desempenho.
- Capturas da interface.
- Demonstração das animações dos olhos.
- Evidências da fidelidade à referência artística.
- Riscos.
- Pendências.
- Parecer técnico.

Verificar se todos os recursos gráficos e sonoros necessários estão incorporados à distribuição.

O executável não deverá depender de arquivos externos presentes na pasta pessoal do proprietário.

### 28. Restrições de execução

É expressamente proibido:

- Iniciar antes da autorização do proprietário.
- Modificar ou excluir a imagem original.
- Substituir a referência artística sem autorização.
- Substituir o executável de produção.
- Alterar dados de produção.
- Remover funcionalidades homologadas.
- Introduzir serviços pagos.
- Criar métricas fictícias.
- Ocultar falhas.
- Realizar commit ou push sem autorização.
- Publicar versões sem autorização.
- Iniciar etapas posteriores automaticamente.
- Aprovar a própria implementação em nome do proprietário.

### 29. Critérios finais de aprovação

A Etapa 2D somente poderá ser considerada homologada quando:

1. O Simão apresentar uma identidade felina adulta, séria e sofisticada.
2. O personagem respeitar a referência visual fornecida.
3. O acabamento em grafite escuro aproximar-se visualmente do preto.
4. A geometria, os circuitos e a cruz estiverem preservados conforme o protótipo aprovado.
5. Os olhos apresentarem animações coloridas e transições suaves.
6. As animações corresponderem aos estados reais do sistema.
7. A iluminação reagir adequadamente à voz.
8. A interface apresentar qualidade visual consistente.
9. Os modos compacto, central e imersivo funcionarem.
10. A identidade sonora estiver integrada.
11. Os recursos OLED estiverem disponíveis.
12. O desempenho estiver dentro dos limites aprovados.
13. Todas as funcionalidades anteriores permanecerem operacionais.
14. As políticas de segurança permanecerem intactas.
15. Os testes obrigatórios estiverem documentados.
16. O executável funcionar independentemente do caminho original da imagem.
17. O custo operacional adicional permanecer em R$ 0,00.
18. O proprietário aprovar expressamente o resultado.

### 30. Princípio central

O Simão não deverá parecer apenas um programa com um personagem animado.

Sua identidade deverá transmitir a presença de uma inteligência artificial pessoal, madura, discreta e confiável.

A tecnologia deverá ser percebida pela precisão das interações, pela qualidade da interface e pela coerência entre seus estados operacionais e suas manifestações visuais.

A referência artística deverá orientar toda a transformação, preservando a personalidade felina e a estética escura definida pelo proprietário.

**O felino representa a identidade.**

**Os olhos representam a atividade.**

**A interface representa o controle.**

Ao concluir cada subetapa, PARE.

Aguarde a autorização expressa do proprietário antes de prosseguir.

**Não iniciar nenhuma etapa posterior à 2D sem uma nova especificação e autorização formal.**
