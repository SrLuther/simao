# SIMÃO — ETAPA 2C | MULTI-ENGINE

## 1. Objetivo

Transformar o Simão em um assistente pessoal independente de um único provedor de inteligência artificial.

Expandir a arquitetura atual para suportar 15 novos provedores, além do Gemini e da NVIDIA, totalizando 17 integrações previstas.

A identidade, personalidade, memória, ferramentas e permissões do Simão devem permanecer independentes do motor de inteligência utilizado.

## 2. Provedores previstos

| ID | Provedor | Situação inicial |
|---|---|---|
| 01 | Google Gemini | Existente |
| 02 | NVIDIA | Existente |
| 03 | Groq | Nova integração |
| 04 | OpenRouter | Nova integração |
| 05 | Cloudflare Workers AI | Nova integração |
| 06 | Requesty | Nova integração |
| 07 | AIHubMix | Nova integração |
| 08 | Routeway | Nova integração |
| 09 | Kilo Gateway | Nova integração |
| 10 | LLM.Kiwi | Nova integração |
| 11 | OpenTyphoon | Nova integração |
| 12 | SEA-LION | Nova integração |
| 13 | OVHcloud AI Endpoints | Nova integração |
| 14 | Pollinations | Nova integração |
| 15 | Token Harbor | Nova integração |
| 16 | Cohere | Nova integração |
| 17 | Puter | Nova integração |

## 3. Homologação dos provedores

Antes de implementar cada integração, consultar sua documentação oficial e verificar:

- Disponibilidade de API oficial.
- Cota gratuita renovável.
- Periodicidade da renovação.
- Limites de solicitações e tokens.
- Modelos disponíveis.
- Capacidades multimodais.
- Disponibilidade no Brasil.
- Termos de utilização.
- Possibilidade de utilização sem cobranças.
- Compatibilidade com aplicações pessoais.

Não considerar créditos promocionais temporários como cotas gratuitas recorrentes.

Caso um provedor não atenda aos requisitos, documentar o motivo e apresentar alternativas para aprovação.

Não contabilizar integrações não homologadas como operacionais.

## 4. Política permanente de custo zero

O custo operacional permitido para os serviços de IA é de R$ 0,00.

É expressamente proibido:

- Comprar créditos.
- Ativar assinaturas pagas.
- Selecionar modelos pagos automaticamente.
- Ultrapassar limites gratuitos com geração de cobranças.
- Contornar restrições dos provedores.
- Criar contas adicionais para burlar cotas.

Bloquear provedores cuja gratuidade não possa ser garantida.

## 5. Gerenciador central de inteligência

Implementar um gerenciador unificado de provedores.

Cada integração deverá utilizar um adaptador independente, com interface padronizada.

O gerenciador deverá administrar:

- Autenticação.
- Modelos disponíveis.
- Capacidades.
- Cotas.
- Disponibilidade.
- Latência.
- Taxa de sucesso.
- Prioridade.
- Falhas.
- Renovação de cotas.
- Alternância automática.

Não limitar a arquitetura aos 17 provedores iniciais.

Permitir novas integrações sem reconstruir o núcleo do Simão.

## 6. Modos de operação

### Modo automático

O Simão seleciona o provedor mais adequado conforme a tarefa, disponibilidade, cota e desempenho.

### Modo manual

O usuário seleciona diretamente o provedor e o modelo desejado.

Caso o provedor fique indisponível, informar o usuário e oferecer alternativas, sem realizar uma troca não autorizada.

### Modo preferencial

O usuário define seu provedor favorito.

O Simão utiliza alternativas automaticamente quando o provedor preferido estiver indisponível.

Permitir retorno automático após a renovação da cota.

## 7. Alternância automática

Detectar e tratar:

- Esgotamento de cota.
- Limites temporários de solicitações.
- Modelos indisponíveis.
- Erros de autenticação.
- Falhas de conexão.
- Respostas inválidas.
- Respostas vazias.
- Tempo de resposta excessivo.
- Indisponibilidade do serviço.

Selecionar somente provedores homologados e compatíveis com a tarefa atual.

Preservar o contexto necessário da conversa.

Não repetir operações que já tenham produzido efeitos.

Evitar ciclos infinitos de alternância.

Implementar intervalos progressivos entre novas tentativas e isolamento temporário de provedores instáveis.

## 8. Notificações obrigatórias

Toda troca automática deverá ser comunicada ao usuário.

Exemplo:

"A cota gratuita da NVIDIA foi atingida. Alterei para a Groq. Podemos continuar."

A notificação deverá informar:

- Provedor anterior.
- Provedor atual.
- Motivo da alteração.
- Previsão de renovação, quando conhecida.
- Custo adicional: R$ 0,00.

Disponibilizar notificações por texto e voz.

Não interromper desnecessariamente a conversação.

## 9. Gerenciamento de cotas

Registrar individualmente:

- Limite disponível.
- Consumo atual.
- Unidade de consumo.
- Horário de renovação.
- Última consulta.
- Estado operacional.
- Histórico de utilização.

Suportar cotas renováveis por minuto, hora, dia, semana e mês.

Diferenciar valores oficiais de estimativas locais.

Quando o provedor não informar a cota restante, apresentar "Não informada".

Nunca inventar métricas.

## 10. Seleção inteligente por capacidade

Classificar os provedores conforme suas capacidades reais:

- Conversação.
- Raciocínio.
- Programação.
- Tradução.
- Visão computacional.
- Reconhecimento de voz.
- Síntese de fala.
- Conversação em tempo real.
- Chamadas de ferramentas.
- Pesquisa na internet.

Permitir a utilização de provedores diferentes para funções diferentes.

Exemplo:

- Conversação: Gemini.
- Raciocínio: NVIDIA.
- Transcrição: Groq.
- Tradução: OpenRouter.
- Visão: Cloudflare.

Os exemplos são ilustrativos. A seleção definitiva depende da homologação dos modelos.

## 11. Inteligência adaptativa

Registrar métricas locais de desempenho.

Utilizar essas métricas para melhorar a seleção automática dos provedores.

Considerar:

- Tempo de resposta.
- Taxa de falhas.
- Compatibilidade com a tarefa.
- Consumo de cotas.
- Resultados de testes objetivos.
- Avaliações fornecidas pelo usuário.

Não confundir velocidade com qualidade.

Permitir que o usuário desative a seleção adaptativa.

## 12. Memória independente

A memória pertence ao Simão, não aos provedores.

Durante uma alteração de motor, preservar:

- Personalidade.
- Preferências.
- Contexto relevante.
- Memórias autorizadas.
- Estado das tarefas.
- Permissões.
- Histórico operacional.

Transmitir somente as informações necessárias e autorizadas.

Não compartilhar automaticamente todo o histórico com cada provedor.

## 13. Confiabilidade operacional

Preservar as correções das etapas anteriores.

O modelo não poderá confirmar a execução de uma ferramenta sem evidência fornecida pelo núcleo operacional.

Diferenciar:

- Operação solicitada.
- Operação autorizada.
- Operação executada.
- Operação concluída.
- Operação cancelada.
- Operação com falha.

A troca de provedor não poderá duplicar compromissos, memórias, alterações de arquivos ou outras operações.

## 14. Central visual de provedores

Implementar um painel integrado à identidade visual premium do Simão.

Apresentar:

- Provedor ativo.
- Modelo ativo.
- Modo de seleção.
- Provedores disponíveis.
- Provedores indisponíveis.
- Cotas conhecidas.
- Horários de renovação.
- Latência.
- Histórico de alternâncias.
- Consumo financeiro.
- Capacidades individuais.

Permitir ativar, desativar, configurar e reorganizar provedores.

Utilizar indicadores baseados em estados reais.

Manter estética obsidiana, grafite e ciano, com baixo consumo de recursos.

## 15. Segurança das credenciais

Armazenar as chaves de API utilizando mecanismos seguros do sistema operacional.

Implementar:

- Proteção de credenciais em repouso.
- Mascaramento das chaves na interface.
- Validação individual.
- Substituição e remoção.
- Isolamento entre provedores.
- Comunicação por HTTPS.
- Remoção de segredos dos registros.

Nunca incluir chaves em relatórios, commits, mensagens de erro ou executáveis distribuídos.

## 16. Compatibilidade futura

Preparar a arquitetura para integração com:

- Sistema multiagente.
- Game Overlay.
- Tradutor universal.
- Visão computacional.
- Automação supervisionada.
- Módulos externos.
- Novos provedores.
- Modelos especializados.

Não implementar esses módulos nesta etapa.

## 17. Desempenho

Priorizar processamento em nuvem.

Não baixar modelos de linguagem para execução local nesta etapa.

Implementar carregamento sob demanda, operações assíncronas e liberação de recursos.

Evitar manter conexões simultâneas com todos os provedores.

Medir consumo de RAM, CPU, armazenamento, rede e latência.

## 18. Indisponibilidade total

Caso todos os provedores estejam indisponíveis:

- Informar o usuário.
- Apresentar previsões conhecidas de renovação.
- Preservar tarefas pendentes.
- Manter disponíveis as ferramentas locais independentes de IA.
- Permitir cancelamento.
- Não recorrer a serviços pagos.

## 19. Testes obrigatórios

Executar testes automatizados e reais para:

- Autenticação individual.
- Seleção manual.
- Seleção automática.
- Modo preferencial.
- Esgotamento de cotas.
- Renovação de cotas.
- Alternância de provedores.
- Preservação do contexto.
- Preservação da memória.
- Respostas vazias.
- Modelos indisponíveis.
- Falhas de conexão.
- Cancelamento.
- Prevenção de operações duplicadas.
- Bloqueio de cobranças.
- Segurança das credenciais.
- Compatibilidade com ferramentas.
- Conversação por texto e voz.
- Regressões das etapas anteriores.

Diferenciar testes simulados de testes reais.

Preservar todos os testes anteriormente homologados.

## 20. Documentação e auditoria

Criar:

`docs/relatorios/ETAPA_2C_RELATORIO.md`

Documentar:

- Arquitetura.
- Provedores homologados.
- Fontes oficiais consultadas.
- Condições de gratuidade.
- Modelos disponíveis.
- Resultados dos testes.
- Métricas de desempenho.
- Decisões técnicas.
- Riscos residuais.
- Limitações.
- Pendências.

Atualizar o changelog e o roadmap oficial.

## 21. Entrega

Gerar um executável de homologação isolado da produção.

Informar:

- Caminho do executável.
- Hash SHA-256.
- Arquivos modificados.
- Quantidade de testes aprovados.
- Provedores efetivamente operacionais.
- Provedores pendentes.
- Parecer técnico.
- Roteiro de homologação manual.

## 22. Restrições de execução

Esta especificação não representa autorização imediata para implementação.

Aguardar a homologação das etapas 2A e 2A.1, a conclusão e aprovação da Etapa 2B e a autorização expressa do proprietário.

Não modificar a produção.

Não realizar commit, push, publicação ou alteração de versão sem autorização.

Não iniciar etapas posteriores automaticamente.

## 23. Critério final de aprovação

O Simão deverá funcionar como uma entidade independente dos provedores de inteligência artificial.

O usuário deverá conseguir escolher manualmente seu motor de inteligência ou permitir que o Simão administre essa escolha automaticamente.

A indisponibilidade de um provedor não deverá comprometer toda a aplicação.

O custo dos serviços de IA deverá permanecer em R$ 0,00.

Ao concluir a implementação e os testes, PARE e aguarde a homologação do proprietário.
