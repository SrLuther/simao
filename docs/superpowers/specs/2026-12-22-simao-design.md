# Simão: desenho da fase 1

Status: **aprovado** em 22/12/2026 (o usuário pediu o plano de construção).

## O que é e para quê
Um assistente pessoal no estilo Jarvis, como aplicativo de Windows. Nesta primeira fase, serve para conversar e buscar informações e notícias atualizadas do mundo. Começa simples e cresce quando houver investimento.

## Jeito do Simão
Descontraído, animado e bem-humorado, sempre em português do Brasil. Em notícias sérias, deixa a brincadeira de lado (escolha do Claude).

## O que se vê e se faz
- Um aplicativo com ícone próprio (cabeça de gato preto), aberto com dois cliques, em janela própria.
- Na janela: de um lado, o gato preto, o histórico da conversa, o campo para digitar e o botão de enviar; do outro, um **navegador integrado**, que pode ser escondido.
- O navegador tem barra de endereço, voltar, avançar e recarregar. O motor de busca padrão é o **Google**: o que for digitado na barra e não for um endereço vira uma pesquisa no Google.
- Dá para pedir ao Simão que resuma a página aberta no navegador.
- Quando ele não consegue responder com as notícias nem com a Wikipédia, abre a pesquisa no Google no navegador integrado.
- Ao pedir notícias ou um fato recente, o Simão pesquisa, resume em português do Brasil e mostra os links das fontes, com a data de cada notícia.
- Os links das fontes abrem no navegador integrado.
- Na primeira abertura, o aplicativo pede uma chave gratuita: da **Nvidia**, do **Google (Gemini)** ou as duas.
- Nas configurações, você escolhe qual usar primeiro e pode trocar quando quiser. Com as duas, se a cota de uma acabar ou ela falhar, o Simão **tenta a outra sozinho** e avisa na tela qual está usando.
- **Conversa por voz:** você fala e o Simão responde falando, em português do Brasil. O texto aparece na janela, e digitar continua possível.
- Há **sempre um botão de falar** (e uma tecla de atalho). Se o Simão estiver falando e você apertar, ele para na hora e passa a escutar.
- Nas configurações, dá para ligar também o chamado por voz: você diz **"Simão"** e ele atende. O botão continua valendo. A opção começa desligada, e a janela mostra quando o microfone está escutando (escolhas do Claude).
- Há um campo onde você diz **como quer ser chamado**, digitando ou falando.
- Ao ouvir ou ler **"Olá, Simão"**, ele responde com uma **saudação variada**, usando o seu nome (por exemplo, "Olá, [nome], como é que você está hoje?").
- **Memória:** o Simão identifica coisas sobre você e o seu jeito, guarda no computador e usa para ajustar a forma de conversar.
- Há uma tela para **ver, corrigir e apagar** o que ele guardou, e para desligar a memória (escolha do Claude).
- A janela mostra a **hora e a data locais** do computador.
- Há um **atalho na área de trabalho**, criado pelo próprio aplicativo.
- Nas configurações: **iniciar junto com o Windows**, que pode ser ligado ou desligado (começa desligado, escolha do Claude).
- O Simão consegue ver o que está no navegador integrado. Quando você pede ("procure por isso e resuma"), ele faz a pesquisa no Google dentro do aplicativo e resume o que aparece.
- Para ver a página, ele pode usar o texto e também uma captura de imagem da área do navegador (não da tela inteira do computador).

- **Aparência:** tema claro ou escuro, escolhido nas configurações (começa no claro). Visual aprovado em `docs/visual/moderno.png`, com atalhos para notícias, resumir a página e pesquisar.

- **Previsão do tempo do dia** (acrescentada em 22/12/2026): aparece no painel e pode ser perguntada. A cidade é estimada pela internet (o endereço IP vai para o serviço ipwho.is) ou digitada nas configurações. Dados do Open-Meteo, sem chave.

- **Dois cérebros** (acrescentado em 22/12/2026): um modelo rápido conversa; nas perguntas pesadas ele avisa que vai pensar e passa para um modelo mais forte. Se o forte falhar, o rápido responde.

- **Gerenciador de arquivos** (acrescentado em 22/12/2026, aprovado pelo usuário com o aviso de instalador sem assinatura): nas configurações o Simão verifica se o RustyFiles está instalado; se não, oferece baixar do lançamento oficial, confere o SHA-256 e abre o instalador. Pedidos de abrir pasta vão para ele, ou para o Explorador. Só abre pastas: não move nem apaga.

- **Conversa ao vivo** (acrescentada em 22/12/2026, aprovada pelo usuário sabendo que o áudio vai para o Google): botão Conversar com o Gemini Live, voz natural, interrupção por voz, com as funções do Simão. As respostas do modo de texto também usam voz natural do Gemini, com a do Windows de reserva.

## Fora desta fase
Para fases seguintes: tarefas no computador, sempre com confirmação, e outras integrações. Também ficam fora: guardar o histórico completo das conversas entre sessões (a memória guarda só o que for aprendido sobre você) e instalador.

O **resumo de e-mails** também fica fora desta fase: está registrado em [ideias futuras](../../ideias-futuras.md).

## Restrições
- Somente português do Brasil.
- Custo zero: faixas gratuitas da Nvidia e do Gemini. Os limites do Gemini ainda precisam ser conferidos. Nvidia: cerca de 40 pedidos por minuto na maioria dos modelos, para testes e protótipos, não para produção; informação de sites de terceiros, a confirmar).
- O que for dito ao Simão vai para os servidores da Nvidia. Os termos de busca vão para o Google, o serviço de notícias e a Wikipédia. O texto ou a imagem de uma página só vai para a Nvidia quando você faz um pedido sobre ela.
- **Gemini gratuito:** pelos termos do Google, o que é enviado e respondido pode ser usado para melhorar os produtos deles e lido por revisores humanos, e eles desaconselham enviar informações pessoais. Isso vale para conversas, páginas, imagens e o que for usado da memória.
- Onde este texto diz que algo vai para a Nvidia, vale também para o Google quando o Gemini estiver em uso.
- A memória fica gravada só no computador, em `%APPDATA%\Simao`, mas o que for usado numa resposta vai junto para os servidores da Nvidia. Senhas, documentos e dados bancários não são guardados (escolha do Claude).
- Voz (escolha do Claude, a testar): o que você fala é transcrito no próprio computador (`faster-whisper`, um reconhecedor gratuito), e as respostas usam uma voz em português do Windows. O áudio não sai do computador, inclusive na escuta do chamado "Simão". A detecção do nome ainda precisa ser testada.
- O Simão não pesquisa no Google por conta própria, só quando você pede. Mesmo assim, ler os resultados por programa é uma área cinzenta nos termos do Google (a versão atual não foi conferida), e o Google pode exigir verificação ou bloquear. A API oficial de busca não aceita clientes novos e tem encerramento previsto para 1º de janeiro de 2027.
- Computador: Windows, Python 3.12, GTX 1650 SUPER de 4 GB. O modelo roda na nuvem, não no computador.

## Formas consideradas
| Forma | A favor | Contra |
|---|---|---|
| Página no navegador | Rápida e já com visual | Não é um aplicativo |
| Terminal | A mais rápida | Sem rosto |
| **Aplicativo de desktop (escolhida)** | É o que o usuário quer | Mais trabalho |

## Como é feito (escolhas do Claude, pode mudar)
- **Python** com `PySide6` (Qt WebEngine, um navegador baseado no Chromium) e empacotado em `.exe` com PyInstaller. O `pywebview`, cogitado antes, é mais leve, mas não serve tão bem para um navegador com barra própria. O `.exe` fica maior, na casa de centenas de MB.
- Partes separadas:
  - **Janela:** a conversa na tela.
  - **Navegador:** a área de navegação, a busca no Google e a entrega do texto da página aberta.
  - **Conversa:** decide se precisa pesquisar, pesquisa e monta a resposta.
  - **Modelo:** única parte que fala com a Nvidia e o Gemini; escolhe o provedor e passa para o outro quando um falha.
  - **Notícias:** lê feeds RSS gratuitos em português (Google Notícias e Agência Brasil). Para outros fatos, consulta a Wikipédia em português.
  - **Memória:** guarda, mostra e apaga o que foi aprendido, e entrega à conversa o que for útil.
  - **Configuração:** guarda as chaves, a ordem dos provedores e os modelos em `%APPDATA%\Simao`, fora do código.
- Ver imagens exige um modelo que entenda imagens; a disponibilidade gratuita e a qualidade em português ainda precisam ser testadas.
- O modelo específico é escolhido na construção, testando o português entre os marcados como gratuitos.

## Quando algo falha
Sem internet, chave inválida, limite atingido ou feed fora do ar: mensagem clara em português, sem fechar o aplicativo. Se a busca falhar, o Simão avisa e não inventa notícia.

## Pronto quando
1. O `.exe` abre a janela com o gato preto.
2. "Quais as notícias de hoje?" devolve um resumo em português, com links e datas.
3. Uma conversa comum funciona sem pesquisa desnecessária.
4. Sem internet, aparece o aviso em vez de erro técnico.
5. Uma pesquisa digitada na barra abre no Google, dentro do aplicativo.
6. "Resuma esta página" devolve um resumo em português da página aberta.
7. O atalho na área de trabalho abre o Simão.
8. A opção de iniciar com o Windows liga e desliga.
9. O Simão descreve corretamente o que está visível no navegador.
10. A hora e a data aparecem corretas.
11. Uma pergunta falada em português é entendida e respondida em voz alta.
12. Apertar o botão enquanto o Simão fala o interrompe e ele passa a escutar.
13. Com o chamado ligado, dizer "Simão" faz ele atender; desligado, não.
14. "Olá, Simão" recebe uma saudação com o seu nome, que varia.
15. Algo aprendido numa sessão é lembrado na seguinte, e o que for apagado não volta a ser usado.
16. Com as duas chaves, quando um provedor atinge o limite, a resposta vem do outro.

Conversa, modelo, notícias, configuração, memória e a regra de endereço ou pesquisa têm testes automáticos, sem depender da internet.
