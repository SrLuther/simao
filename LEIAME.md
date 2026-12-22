# Simão

Assistente pessoal com cara de gato preto, para Windows.

## Como abrir
Abra `dist\Simao\Simao.exe` uma vez. Ele cria o atalho "Simão" na área de trabalho.
A pasta `dist\Simao` precisa ficar inteira no lugar.

## Chaves (gratuitas)
- Nvidia: https://build.nvidia.com
- Gemini: https://aistudio.google.com/apikey

Cole em **Configurações** dentro do Simão. Uma basta; com as duas, ele troca sozinho quando uma falha.
Nunca mande a chave por conversa ou e-mail.

## Privacidade
- O que você pergunta vai para a Nvidia ou o Google (Gemini). No plano gratuito do Gemini, revisores humanos podem ler.
- A sua voz é transcrita no computador; o áudio não é enviado nem gravado.
- A previsão do tempo usa o seu endereço IP (ipwho.is) para estimar a cidade, a não ser que você digite uma.
- Chaves e memória ficam em `%APPDATA%\Simao`, sem criptografia.

## Arquivos
Diga "abra a pasta Downloads". Se o [RustyFiles](https://github.com/gelenmedya/rustyfiles) estiver instalado, abre nele. Dá para instalá-lo em Configurações; o instalador dele ainda não é assinado.

## Voz
Botão **Falar** ou Ctrl+Alt+S. O chamado "Simão" se liga nas configurações.

## Para quem for mexer no código
`.venv\Scripts\python -m pytest` e `.venv\Scripts\pyinstaller simao.spec`.
