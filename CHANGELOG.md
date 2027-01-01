# Mudanças do Simão

Numeração `MAIOR.MENOR.CORREÇÃO`: o número do meio sobe quando entra função nova; o último, quando é só
conserto. Enquanto a primeira fase não for conferida por inteiro, o primeiro número fica em 0; a 1.0.0 é
a primeira versão aprovada. As versões 0.1.0 a 0.3.0 foram numeradas depois, a partir do histórico.

## [0.7.0] - 01/01/2027
Pré-lançamento: a BytePlus e arquivos Office e PDF reais ainda não foram testados.

### Novo
- **Novo visual:** o Simão agora é uma pantera negra, com os olhos mudando de cor conforme o que ele está
  fazendo, e o estado também escrito.
- Modos **compacto** (janelinha flutuante) e **imersivo** (tela cheia), e o menu **Central**.
- **Aparência e sons:** cores, intensidade, movimento reduzido, modo para tela OLED, tamanho do texto, perfis de
  desempenho e sons próprios, que dá para desligar.
- A janela de tarefas mostra o identificador de cada tarefa.
- **Motores de IA:** além de Nvidia e Gemini, dá para usar Groq, OpenRouter, Cloudflare, Requesty, Cohere,
  SEA-LION e Token Harbor, só em planos gratuitos, com chave sua. O Simão troca quando um falha ou fica sem
  cota e avisa. Painel em Configurações → Motores de IA.
- **BytePlus (ByteDance Seed)** como motor extra, o último da fila. A cota gratuita deles não consta como
  renovável: ligue "Free Tokens Only" no painel da BytePlus antes de usar, ou o excedente é cobrado.
- **Anexar arquivo ou imagem** (PDF, Word, Excel, PowerPoint, texto) e perguntar sobre ele.
- **Resposta detalhada** por escrito, com código formatado e botão de copiar.
- **Criar imagem**, pela cota gratuita da Cloudflare.
- **Permissões e segurança**, em Configurações: o que o Simão pode fazer, em quais pastas, quais
  ferramentas e o histórico.
- Abrir uma pasta fora das pessoais (Downloads, Documentos...) agora pede a sua autorização.
- **Tarefas:** escreva "tarefa: ..." e o Simão monta um plano, pede sua aprovação e executa. O botão
  Tarefas mostra o que está sendo feito, com pausar, continuar, interromper e cancelar.
- **Níveis de autonomia**, do consultivo (não executa nada) ao autônomo supervisionado.
- Uma tarefa concluída pode repetir todo dia, no nível proativo ou autônomo.
- **Overlay para jogos** (Ctrl+Alt+O): janela por cima da tela para ler o texto de uma região que você marcar,
  com o leitor de texto do próprio Windows. Ajustes em Configurações → Overlay para jogos.
- **Tradução no overlay:** o que for lido aparece traduzido e pode ser ouvido; você responde falando em
  português e copia a resposta no idioma da mensagem. O Simão não envia nada ao jogo.
- No overlay, o modo economia agora só traduz quando você pede, poupando a cota.
- Botão para instalar o pacote de leitura de outro idioma, com a confirmação de administrador do Windows.

### Corrigido
- O Simão podia responder "me perdi" depois de guardar o que você pediu, ou confirmar algo que não guardou.
- "Lembre que..." podia virar pergunta de horário da agenda.
- Falha ao gravar memória, agenda ou nome deixava o programa achando que tinha gravado.
- O modelo forte da Nvidia não respondia mais (erro 404) e foi trocado pelo `nemotron-3.5-super`.
- Um pedido por texto podia ficar minutos sem resposta, ou prender a tela. Agora avisa a demora aos 60 s e
  desiste, dizendo isso, aos 180 s.
- Com um provedor mudo, o raciocínio por voz estourava o prazo antes de o outro responder.
- O aviso "não gravei nada novo" podia sair duas vezes, ou depois de um "anotado".
- O mesmo fato escrito de outro jeito ("gosto de café", "gosta de cafe") virava dois registros.
- Resultados de contas apareciam por extenso no chat; agora vêm em algarismos.

### Interno
- Etapa 2A: registro central de ferramentas (`simao/nucleo/`), usado pela conversa por texto e pela voz.
  O Simão faz as mesmas coisas de antes. Detalhes em `docs/nucleo-de-ferramentas.md`.
- Etapa 2B.1: toda ferramenta passa pela política de `simao/nucleo/seguranca.py`.
- Etapa 2B.4: `simao/tradutor.py` e ditado em `simao/voz/escuta.py`.
- Etapa 2B.3: `simao/ocr.py`, `simao/atalhos.py` e `simao/ui/overlay.py`, sem dependência nova.
- Etapa 2B.2: `simao/nucleo/tarefas.py` (plano, conferência do efeito e retomada) e preparação para
  módulos externos, que ainda não instala nem executa nada.

## Etapa 1 (Robustez), em produção desde 27/12/2026 (versão ainda 0.6.0, sem Release)
### Novo
- Botão **Testar** ao lado de cada chave, em Configurações.
- Avisos falados, gravados no computador, quando a conversa ao vivo cai, volta ou não pode continuar.
- Registro de falhas em `%APPDATA%\Simao\simao.log`, sem chaves nem e-mails.
- Abrir o Simão de novo mostra a janela que já está aberta.

### Corrigido
- A conversa ao vivo encerrava na terceira queda, mesmo com muito tempo entre elas. Agora reconecta com
  espera crescente, e a contagem zera depois de meio minuto de conversa estável.
- Se o Gemini ficasse mudo depois de ouvir, a conversa não voltava sozinha.
- Uma ação presa travava a conversa ao vivo. A que passa do prazo é cancelada quando dá; quando não dá,
  o Simão diz que continua em execução, não a repete e avisa quando terminar.
- Ligar o acesso remoto tem prazo maior que a espera pela sua confirmação.
- Barulho transcrito pelo Gemini não faz mais reconectar nem conta como você ter falado.
- O aviso de privacidade aparecia cortado em Configurações, que agora rola e cabe em telas pequenas.
- O registro de falhas não guarda mais a mensagem dos erros, que podia repetir o que foi conversado.
- Falhas diferentes davam a mesma mensagem (internet, cota, chave, microfone e som agora têm a sua).
- Chave do Gemini inválida aparecia como "erro 400".

## [0.6.0] - 22/12/2026
### Novo
- A agenda aparece ao lado da conversa, com os botões Navegador e Agenda para alternar.

### Corrigido
- A agenda perguntava o dia e a hora sem parar, mesmo depois de informados.
- O que era marcado na agenda também ia parar na memória sobre o usuário.

## [0.5.0] - 22/12/2026
### Novo
- Agenda: marcar, consultar e desmarcar por texto ou voz, com aviso na hora, e o botão Agenda.
- Ligação opcional com o Google Agenda (passo a passo em `docs/google-agenda.md`).
- Acesso remoto pelo TailRemote: instalar em Configurações; ligar (sempre com confirmação na tela), desligar e
  consultar por texto ou voz, só pelo Tailscale.

A ligação com o Google e o TailRemote ainda não foram testados de verdade, só com respostas simuladas.

## [0.4.0] - 22/12/2026
### Novo
- Previsão do tempo de amanhã e dos próximos dias.
- Número da versão em Configurações e este registro de mudanças.
- Documentação completa do projeto em `docs/PROJETO.md`.

### Corrigido
- "Pensando..." sem fim, sem voz e sem atender ao chamado, quando a cota da voz natural acabava.
- Pergunta sobre amanhã respondida com o tempo de hoje.

### Interno
- Ajustes de estilo na janela e verificador de ortografia em português.

## [0.3.0] - 22/12/2026
### Novo
- Conversa ao vivo por voz e voz natural.
- Aro colorido e animado em volta do gato, com o estado escrito.
- Botão de silenciar.
- Lista de palavras que ele deve acertar e opção de transcrever pelo Google.

### Corrigido
- Chamado "Simão" que não respondia.
- O Simão ouvia a própria voz e se interrompia.

## [0.2.0] - 22/12/2026
### Novo
- Modelo mais forte para perguntas difíceis.
- Abrir pastas, com o gerenciador de arquivos RustyFiles.

## [0.1.0] - 22/12/2026
Primeira versão.

### Novo
- Conversa em português com Nvidia e Gemini, com troca automática.
- Notícias, Wikipédia, previsão do tempo de hoje e navegador integrado.
- Voz pelo botão e pelo chamado "Simão".
- Memória, saudações, temas claro e escuro, atalho e início com o Windows.
