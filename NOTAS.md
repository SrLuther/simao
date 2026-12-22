# Projeto Simao: notas da conversa (22/12/2026)

Desenho ainda não aprovado. Nada foi construído. Itens da chamada de voz vêm de transcrição e devem ser confirmados.

## Decisões
- O Simão é um **aplicativo** de computador, não uma página no navegador (confirmado pelo usuário em 22/12/2026).
- A conversa **por voz** entra já na primeira fase (22/12/2026). Os demais itens da fase 1 estão no desenho em `docs/superpowers/specs/2026-12-22-simao-design.md`, que substitui as fases abaixo.

## Ideia
- Assistente pessoal no estilo Jarvis, no computador (Windows), com IA gratuita (de preferência da Nvidia) e acesso à internet.
- Começar simples e crescer quando houver investimento.
- Uso inicial: buscar informações e notícias atualizadas do mundo.
- Conversa somente em português do Brasil.

## Identidade
- Nome: Simão (pasta e projeto: `Simao`, sem til).
- Visual: cabeça de um gato preto.

## Fases propostas (chamada de voz)
1. Conversa com busca de notícias na internet, com resumo em português.
2. Voz (falar e ouvir).
3. Tarefas no computador, sempre pedindo confirmação antes de ações delicadas.
4. Palavra de ativação e integrações maiores.

Arquitetura sugerida: manter o modelo de IA separado do resto, para poder trocar depois.

## Pontos de atenção
- O que for dito ao assistente vai para os servidores do provedor de IA.
- Confirmar as condições e limites atuais da faixa gratuita da Nvidia.
- Python 3.12 e Node 20 instalados. Placa GTX 1650 SUPER (4 GB).
