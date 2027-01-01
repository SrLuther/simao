# Simão: documentação do projeto

Situação em 22/12/2026, versão 0.6.0. O que mudou em cada versão está no [registro de mudanças](../CHANGELOG.md).

## 1. O que é

O Simão é um assistente pessoal no estilo Jarvis, com a cara de um gato preto, feito como **aplicativo para Windows**. Ele conversa por texto e por voz, em português do Brasil, busca notícias e informações atualizadas, tem um navegador próprio e lembra o que aprende sobre quem usa.

A ideia é começar simples, usando inteligência artificial gratuita (Nvidia e Google Gemini), e crescer quando houver investimento.

**Jeito dele:** descontraído, animado e bem-humorado. Em notícias graves, fica sério.

**Estágio atual:** primeira fase construída e em uso para testes. Funciona, mas ainda não passou por uma conferência final de todos os critérios (ver a seção 8).

## 2. O que ele faz hoje

### Conversa
- Responde por texto ou por voz.
- **Dois cérebros:** um modelo rápido conversa; nas perguntas pesadas (cálculos, análises, planos, redação) ele avisa que vai pensar e passa para um modelo mais forte.
- Saudação variada, com o seu nome, ao ouvir ou ler "Olá, Simão".
- Você escolhe como quer ser chamado.

### Voz
| Forma de falar | Como funciona |
|---|---|
| Botão **Falar** ou Ctrl+Alt+S | Ouve um pedido, transcreve e responde em voz alta. Apertar enquanto ele fala interrompe. |
| Chamado **"Simão"** (opcional, começa desligado) | O microfone fica aberto esperando o nome. |
| Botão **Conversar** | Conversa ao vivo, como uma ligação, com voz natural. Encerra após 5 minutos de silêncio. |

- **Silenciar** fecha o microfone.
- Se a conversa ao vivo cair, ele avisa com uma frase gravada (funciona sem internet) e reconecta sozinho, com espera crescente, por cerca de um minuto e meio. Chave recusada e limite de uso encerram com mensagem própria. Se o Gemini não reagir 12 segundos depois de um pedido seu, ele reconecta (barulho não conta). Cada ação tem tempo limite: a que dá é cancelada, a que não dá continua sob controle e não é repetida.
- Ele não se escuta: enquanto fala, o microfone é ignorado. Na conversa ao vivo há a opção de interromper falando, indicada só com fone.
- Campo **"Palavras que ele deve acertar"** para nomes e lugares que o reconhecimento costuma errar.
- Vozes naturais do Gemini, com a voz do Windows de reserva. No plano gratuito, a voz natural das respostas tem cerca de **10 falas por dia por modelo** (são dois); depois disso ele usa a do Windows. A conversa ao vivo tem cota própria.

### O aro em volta do gato
| Cor | Significado |
|---|---|
| Azul | Ouvindo você |
| Verde | Falando |
| Amarelo | Pensando |
| Laranja | Em repouso, esperando "Simão" |
| Vermelho | Só escuta pelo botão |
| Cinza | Microfone silenciado |

O aro é animado, com desenhos diferentes para a sua fala e para a do Simão, e há um texto dizendo o estado.

### Informação e internet
- **Notícias:** Google Notícias e Agência Brasil, resumidas, com links e datas.
- **Consulta de fatos:** Wikipédia em português.
- **Previsão do tempo:** hoje, amanhã e até daqui a 6 dias, para a cidade detectada ou informada. O painel mostra o dia de hoje.
- **Navegador integrado:** pesquisa no Google, resume a página aberta e consegue olhar a imagem da área do navegador (não a tela inteira do computador).
- Ele só pesquisa no Google quando você pede, ou quando as notícias e a Wikipédia não trazem resultado.

### No computador
- Abre pastas, por exemplo "abra a pasta Downloads", no [RustyFiles](https://github.com/gelenmedya/rustyfiles) ou no Explorador de Arquivos. Não move nem apaga nada.
- Pode instalar o RustyFiles pelas configurações (o instalador dele ainda não é assinado).
- **Acesso remoto** pelo [TailRemote](https://github.com/LewisOrton/tailremote): ver e controlar o PC pelo navegador, via Tailscale. Por texto ou voz: ligar, desligar e perguntar se está ligado (ver abaixo).
- Atalho na área de trabalho e opção de iniciar com o Windows.
- Hora e data locais na janela.

### Acesso remoto

- **Ligar** exige sempre um clique em "Sim, ligar" numa caixa na tela, que começa em "Não" (e vale "não" depois de 2 minutos). A fala ou o modelo sozinhos não ligam. Na conversa por texto, o pedido precisa mencionar o acesso remoto; na conversa ao vivo, fica bloqueado depois de ler algo da internet. O Simão nunca liga sozinho nem ao iniciar.
- **Desligar** não pede confirmação. O Windows pode pedir permissão de administrador se o TailRemote estiver instalado como serviço.
- **Só Tailscale:** recusa se o Tailscale não estiver instalado e conectado, sem certificados HTTPS, ou se a "Rede direta" do TailRemote estiver ligada. Se depois de ligar ele não tiver o endereço seguro ou abrir a rede local, o Simão desliga.
- **Aviso** vermelho na janela enquanto estiver ligado, mesmo que ligado por fora. A cada 5 segundos ele olha a porta local 17581; o endereço é relido uma vez por minuto.
- **Instalação:** em Configurações; baixa só do lançamento oficial no GitHub, confere o SHA-256 e marca como arquivo da internet. Recusa instalar sem o Tailscale conectado.

#### Riscos (conferidos no código-fonte da versão 2.4.0)

| Risco | Detalhe |
|---|---|
| Controle total sem senha | No modo Tailscale, qualquer aparelho da rede (inclusive de máquinas compartilhadas) entra, limitado só pelas regras (ACLs) do Tailscale. Proteja a conta do Tailscale com verificação em duas etapas. |
| Liga sozinho | O instalador vem com "Permitir desbloqueio remoto" marcado: cria um serviço que já inicia e volta a cada boot. Sem o serviço, a primeira abertura o coloca para iniciar com o Windows. "Desligar" pelo Simão não desfaz essas opções. |
| Rede local | Se o TailRemote for aberto sem o Tailscale instalado, liga a "Rede direta" (HTTP sem criptografia). O Simão recusa ligar assim, mas não controla o que for aberto por fora. |
| Rota que sobra | A publicação `tailscale serve` na porta 7443 continua configurada depois de desligar. Outro programa que passasse a usar a porta local 17581 ficaria visível na rede Tailscale. |
| Programa de terceiro | O SHA-256 garante que o arquivo é o publicado, não que seja seguro. Instala como administrador, cria regra no firewall e tem atualizador próprio. |
| Endereço na conversa | O endereço (nome da máquina e da rede) vai no histórico para a Nvidia ou o Google, e é lido em voz alta. |

### Memória
- Guarda fatos curtos sobre você e usa para ajustar a conversa.
- Você pode ver, corrigir, apagar ou desligar.
- Há um filtro para não guardar senhas, documentos e dados bancários. Ele não é infalível.
- O histórico completo das conversas não é guardado entre uma abertura e outra.

### Agenda
- Marca, lista (hoje, amanhã, esta semana, um dia) e desmarca compromissos, por texto, voz e conversa ao vivo. O botão **Agenda** mostra e apaga.
- Sem horário claro, data inválida ou no passado, ele pergunta. A confirmação repete dia e hora. Se mais de um combina com o pedido de desmarcar, ele lista e pergunta qual.
- Na hora marcada escreve e fala o lembrete, uma única vez; o que venceu com o aplicativo fechado é avisado ao abrir. Ocupado, ouvindo ou em conversa ao vivo, escreve na hora e fala depois.
- Não cria repetição diária ou semanal.
- **Google Agenda (opcional, começa desligado):** com a conta ligada, mostra e lembra também os eventos da agenda principal (hoje até 90 dias), cria e apaga nos dois lados, e pergunta antes de apagar o que não foi ele que criou. Sem internet ou com a autorização vencida, a agenda local segue e o que faltou é enviado depois. Ver [como ligar](google-agenda.md).

### Aparência
Tema claro (padrão) ou escuro.

## 3. Como usar

1. Abra `dist\Simao\Simao.exe` (ou o atalho "Simão"). A pasta `dist\Simao`, com cerca de 860 MB, precisa ficar inteira no lugar.
2. Em **Configurações**, cole ao menos uma chave gratuita:
   - Nvidia: https://build.nvidia.com
   - Gemini: https://aistudio.google.com/apikey
3. A voz natural e a conversa ao vivo precisam da chave do Gemini. O botão **Testar** confere cada chave.

Na primeira vez que usar a voz, ele prepara o reconhecimento, o que demora um pouco. Nunca mande as chaves por conversa ou e-mail.

## 4. Para onde vão os seus dados

| O quê | Para onde | Quando |
|---|---|---|
| Perguntas, memória usada na resposta, texto ou imagem de página pedida | Nvidia ou Google | Sempre que ele responde com IA |
| Texto das respostas | Google | Para gerar a voz natural, mesmo que a resposta tenha vindo da Nvidia |
| Áudio da conversa ao vivo | Google | Só durante o **Conversar** |
| Áudio do botão **Falar** | Fica no computador | A não ser que você escolha o Google para transcrever |
| Áudio do chamado "Simão" | Fica no computador | Sempre; o texto do pedido segue para a IA |
| Termos de busca | Google, serviço de notícias, Wikipédia | Ao pesquisar |
| Endereço IP | ipwho.is | Para estimar a cidade, se você não digitar uma |
| Cidade ou coordenadas | Open-Meteo | Na previsão do tempo |
| Texto, dia e hora dos compromissos | Google Agenda | Só com o Google Agenda ligado, inclusive os marcados antes de ligar |
| Eventos consultados (título, dia e hora) | Nvidia ou Google | Na conversa ao vivo, ao listar ou desmarcar. Na escrita, a lista fica no histórico que segue com a próxima pergunta |
| Lembretes e listas lidos em voz alta | Google | Com a voz natural |
| Tela, som, teclado e arquivos do computador | Aparelho que se conectar, pela rede Tailscale | Só com o acesso remoto ligado |

No **plano gratuito do Gemini**, o Google pode usar o que é enviado para melhorar produtos, e revisores humanos podem ler. Não diga nada sigiloso.

Chaves, configurações, memória e compromissos (`agenda.json`, inclusive a cópia dos eventos do Google) ficam em `%APPDATA%\Simao`, **sem criptografia**. A exceção é `google.json` (ID, segredo e token do Google Agenda), protegido pelo Windows (DPAPI): só a sua conta neste computador abre.

As falhas ficam registradas em `%APPDATA%\Simao\simao.log`, no próprio computador, sem as chaves, os códigos de acesso, os e-mails nem o que é conversado.

Conteúdo vindo da internet é tratado como informação, nunca como ordem. Na conversa ao vivo, depois de ler algo da internet, o Simão não abre pastas, não grava memória, não pesquisa, não marca nem desmarca e não liga o acesso remoto até você falar de novo. O mesmo vale depois de ler eventos que vieram do Google Agenda: título de evento é informação, nunca ordem.

## 5. Como é feito

**Python 3.12** com **PySide6** (janela e navegador), empacotado em `.exe` com PyInstaller.

| Parte | Arquivo | Função |
|---|---|---|
| Partida | `simao/__main__.py` | Liga as partes |
| Conversa | `simao/conversa.py` | Decide o que fazer e monta a resposta |
| IA | `simao/ia.py` | Fala com Nvidia e Gemini; troca quando um falha |
| Notícias e Wikipédia | `simao/fontes.py` | Busca as informações |
| Tempo | `simao/tempo.py` | Previsão e localização |
| Memória | `simao/memoria.py` | Guarda o que foi aprendido |
| Arquivos | `simao/arquivos.py` | Pastas e RustyFiles |
| Acesso remoto | `simao/remoto.py` | Instalar, ligar, desligar e consultar o TailRemote |
| Configuração | `simao/configuracao.py` | Opções e chaves |
| Agenda | `simao/agenda.py` | Compromissos, lembretes e sincronização |
| Google Agenda | `simao/google_agenda.py` | Autorização e chamadas ao Google |
| Windows | `simao/windows.py` | Atalho, tecla global, início automático, proteção de segredos |
| Falhas e registro | `simao/falhas.py`, `simao/registro.py` | Que falha foi, o que dizer e o que anotar |
| Prazo e cancelamento | `simao/voz/acoes.py`, `simao/cancelamento.py` | Ações demoradas, sem repetir |
| Barulho ou pedido | `simao/voz/ruido.py` | Quando esperar resposta |
| Cópia única | `simao/instancia.py` | Só um Simão aberto por vez |
| Teste de chaves | `simao/chaves.py` | Botão Testar |
| Ferramentas | `simao/nucleo/` | O que o Simão sabe fazer, registrado uma vez para texto e voz |
| Telas | `simao/ui/` | Janela, aro, histórico, tema, configurações, navegador, agenda |
| Voz | `simao/voz/` | Escuta, transcrição, fala, voz natural, conversa ao vivo |

### Modelos usados

| Uso | Nvidia | Gemini |
|---|---|---|
| Conversa rápida | nemotron-3-nano-omni-30b | gemini-flash-lite-latest |
| Perguntas pesadas | nemotron-3.5-super-vl-120b (provisório) | gemini-flash-latest (não homologado) |
| Imagens | nemotron-3.5-super-vl-120b | gemini-flash-lite-latest |
| Conversa ao vivo | não há | gemini-4-live, gemini-live-1 |
| Voz natural | não há | gemini-3.8-flash-lite-tts, gemini-3.8-flash-tts |

A transcrição no computador usa o `faster-whisper` (modelo "small" no botão, "base" no chamado). Serviços gratuitos mudam: se um modelo sair do ar, é preciso trocar o nome.

O modelo forte da Nvidia é uma escolha provisória; a seleção dinâmica de modelos fica para a etapa 2C. O modelo forte do Gemini segue sem homologação: nos testes de 28/12/2026 devolveu erro 503 ou não respondeu a tempo.

### Para quem for mexer no código

```
.venv\Scripts\python -m pytest
.venv\Scripts\pyinstaller simao.spec
```

O código está num repositório git local, na ramificação `fase-1`, sem cópia na internet.

## 6. O que pretendemos criar

### Já decidido ou conversado
| Item | Situação |
|---|---|
| **Tarefas no computador**, sempre pedindo confirmação antes de ações delicadas | Próxima grande fase. Ainda não desenhada. Hoje ele só abre pastas. |
| **Resumo de e-mails:** vincular contas e resumir, em horário escolhido, o que chegou no dia | Só registrado, sem previsão. Ver [ideias futuras](ideias-futuras.md). |
| **Integrações maiores** | Ideia geral, sem itens definidos. |
| **Crescer com investimento** | A parte de IA é separada do resto, para poder trocar por modelos melhores ou pagos. |

Perguntas em aberto sobre os e-mails: qual provedor (Gmail, Outlook ou outro), se ele só lê (proposta) e o que fazer se o aplicativo estiver fechado na hora marcada.

### Sugestões do Claude, ainda não aprovadas
- **Cópia do código na internet** (repositório privado): hoje, se o disco falhar, perde-se o projeto.
- **Instalador:** um arquivo só, em vez da pasta.
- **Proteger as chaves** com a criptografia do próprio Windows.

## 7. Limitações conhecidas

- Depende de internet e das cotas gratuitas.
- Os lembretes só tocam com o Simão aberto.
- Quem entende "amanhã às 15h" é a IA; o programa confere o formato e se não está no passado, mas não tem como saber se ela supôs um horário. Confira a confirmação.
- O reconhecimento de voz ainda erra, principalmente nomes. A lista de palavras ajuda.
- O chamado "Simão" pode falhar ou disparar sem querer.
- Ler resultados do Google por programa é uma área cinzenta nos termos deles; o Google pode pedir verificação.
- Outras melhorias menores estão em [pendências](pendencias.md).

## 8. O que ainda falta conferir

- Uso com o seu microfone: chamado, conversa ao vivo, silenciar e transcrição.
- Robustez: tirar a internet no meio de uma conversa ao vivo e ouvir os avisos.
- Agenda com a IA e a voz de verdade.
- Google Agenda contra o Google de verdade (os testes usam um Google de mentira).
- A lista "Pronto quando" do [desenho da fase 1](superpowers/specs/2026-12-22-simao-design.md), item por item, no `.exe`.
- Revisão independente do que foi acrescentado depois da primeira revisão: dois cérebros, RustyFiles, conversa ao vivo, aro, silenciar e transcrição.

- Acesso remoto com o TailRemote e o Tailscale de verdade: instalar, ligar, conectar pelo celular, desligar (com e sem o serviço) e o aviso na janela. Só foi testado com programas simulados.

## Outros documentos

- [Política de desenvolvimento](politica-de-desenvolvimento.md)
- [Relatório de homologação da etapa 1](relatorios/ETAPA_01_HOMOLOGACAO.md)
- [Núcleo de ferramentas](nucleo-de-ferramentas.md)
- [Relatório da etapa 2A](relatorios/ETAPA_2A_RELATORIO.md)
- [Relatório da etapa 2B.1, segurança e permissões](relatorios/ETAPA_2B1_SEGURANCA.md) (aprovada em
  29/12/2026)
- [Relatório da etapa 2B.2, autonomia supervisionada](relatorios/ETAPA_2B2_AUTONOMIA.md) (o proprietário
  mandou prosseguir em 29/12/2026; testes por voz por conferir)
- [Relatório da etapa 2B.3, overlay para jogos](relatorios/ETAPA_2B3_OVERLAY.md) (aprovada em
  29/12/2026)
- [Relatório da etapa 2B.4, tradução e resposta por voz](relatorios/ETAPA_2B4_TRANSLATOR.md) (aguarda
  homologação)
- [Relatório final da etapa 2B](relatorios/ETAPA_2B_RELATORIO_FINAL.md) (30/12/2026; aguarda o teste completo)
- [Relatório da etapa 2C, motores de IA](relatorios/ETAPA_2C_RELATORIO.md) (30/12/2026; aguarda o teste completo)
- [Relatório da etapa 2D, experiência visual](relatorios/ETAPA_2D_RELATORIO.md) (30/12/2026; aguarda o teste completo)
- [Relatório da etapa 2E, anexos e imagens](relatorios/ETAPA_2E_RELATORIO.md) (30/12/2026; aguarda teste)
- Por ordem do proprietário (30/12/2026): 2C e 2D seguem sem aprovação intermediária; teste completo no fim.
- [LEIAME](../LEIAME.md): guia rápido.
- [Desenho da fase 1](superpowers/specs/2026-12-22-simao-design.md)
- [Plano de construção](superpowers/plans/2026-12-22-simao-fase-1.md)
- [Ideias futuras](ideias-futuras.md)
- [Pendências](pendencias.md)
- `docs/visual/`: imagens do visual aprovado.
