# Simão

Assistente pessoal com cara de gato preto, para Windows.

Documentação completa: [docs/PROJETO.md](docs/PROJETO.md). Mudanças por versão: [CHANGELOG.md](CHANGELOG.md).

## Como abrir
Baixe o ZIP em [Releases](https://github.com/SrLuther/simao/releases), extraia e abra `Simao\Simao.exe`. Ele cria o atalho
"Simão" na área de trabalho. A pasta `Simao` precisa ficar inteira no lugar. O executável não tem assinatura digital:
o Windows pode exibir o aviso do SmartScreen.

## Chaves (gratuitas)
- Nvidia: https://build.nvidia.com
- Gemini: https://aistudio.google.com/apikey

Cole em **Configurações** dentro do Simão. Uma basta; com as duas, ele troca sozinho quando uma falha.
O botão **Testar** confere a chave que está no campo, antes mesmo de salvar.
Nunca mande a chave por conversa ou e-mail.

## Privacidade
- O que você pergunta vai para a Nvidia ou o Google (Gemini). No plano gratuito do Gemini, revisores humanos podem ler.
- No botão Falar e no chamado, a voz é transcrita no computador. O áudio só vai para o Google na conversa ao vivo, ou se você o escolher para transcrever. Nada é gravado em disco.
- Com a chave do Gemini, o texto das respostas vai para o Google para gerar a voz natural.
- A previsão do tempo usa o seu endereço IP (ipwho.is) para estimar a cidade, a não ser que você digite uma.
- Chaves, memória e compromissos ficam em `%APPDATA%\Simao`, sem criptografia.
- Se você ligar o Google Agenda, os compromissos vão para o Google, e a ligação fica protegida pelo Windows. Os eventos que o Simão lista podem seguir para a Nvidia ou o Gemini.

## Agenda
Diga ou escreva "me lembra de ligar para a Ana amanhã às 15h", "o que tenho hoje?", "o que tenho esta semana?" ou "desmarca a ligação para a Ana". Sem horário claro, ele pergunta. O botão **Agenda** mostra tudo e apaga.
Na hora marcada ele escreve e fala o lembrete, uma vez; se o Simão estava fechado, avisa ao abrir. Não há repetição diária ou semanal.
Para ligar ao **Google Agenda** (opcional), siga [docs/google-agenda.md](docs/google-agenda.md).

## Arquivos
Diga "abra a pasta Downloads". Se o [RustyFiles](https://github.com/gelenmedya/rustyfiles) estiver instalado, abre nele. Dá para instalá-lo em Configurações; o instalador dele ainda não é assinado.

## Acesso remoto
Com o [TailRemote](https://github.com/LewisOrton/tailremote) e o [Tailscale](https://tailscale.com) dá para ver e controlar o PC pelo navegador do celular. Diga "ligar o acesso remoto", "desligar o acesso remoto" ou "o acesso remoto está ligado?". Ligar sempre pede um clique em **Sim, ligar** na tela, e um aviso vermelho fica na janela enquanto estiver ligado.

**Antes de instalar (em Configurações), saiba:**
- É programa de terceiro e dá controle total do computador. Quem está na sua rede Tailscale (inclusive quem você compartilhou a máquina) entra sem senha.
- No instalador, **desmarque "Permitir desbloqueio remoto e controle UAC"**. Marcada, que é o padrão, o acesso liga já na instalação e a cada início do Windows.
- Depois de aberto, ele pode voltar sozinho com o Windows: desative **Iniciar com o Windows** no painel dele.
- É preciso o Tailscale conectado, com MagicDNS e certificados HTTPS ativados em https://login.tailscale.com/admin/dns. O Simão recusa o modo de rede local.

## Estados
A pantera muda a cor dos olhos conforme o que o Simão está fazendo, e o estado aparece também escrito.

## Anexos, respostas longas e imagens
**Anexar** lê PDF, Word, Excel, PowerPoint, texto e imagem (não lê `.doc`, `.xls`, `.ppt` nem PDF digitalizado). O conteúdo vai para o serviço de IA em uso. **Resposta detalhada** responde por escrito, com botão de copiar o código. **Criar imagem** usa a cota gratuita da Cloudflare, com a sua chave.

**Silenciar** fecha o microfone; apertar **Falar** ou **Reativar microfone** abre de novo.
Na conversa ao vivo ele não ouve enquanto fala; para interromper, use o botão (ou ligue a opção, se usar fone).

## Voz
Em Configurações, escreva em "Palavras que ele deve acertar" os nomes e lugares que você usa. O botão Falar transcreve no computador; se preferir, escolha o Google (o áudio é enviado). O chamado "Simão" é sempre no computador.
**Conversar** abre a conversa ao vivo: fale à vontade. O áudio vai para o Google e, no plano gratuito, pode ser revisado por pessoas. Use fone. Encerra sozinha após 5 minutos de silêncio.
As respostas escritas são lidas com a voz natural do Gemini; sem internet ou cota, com a voz do Windows. A cota gratuita é pequena: cerca de 10 falas por dia por modelo, e são dois.

Botão **Falar** ou Ctrl+Alt+S. O chamado "Simão" se liga nas configurações.

## Quando algo falha
Se a conversa ao vivo cair, o Simão avisa em voz (mesmo sem internet) e tenta voltar sozinho por cerca de um minuto e meio. Se o Gemini não reagir 12 segundos depois de um pedido seu, ele reconecta; barulho não conta, e uma palavra solta só conta se você insistir.

Uma ação demorada é cancelada quando ainda não fez nada. Se já não dá para cancelar, ele diz que continua em execução, não a repete e avisa quando terminar.

O que deu errado fica em `%APPDATA%\Simao\simao.log` (até 2 MB, os mais antigos são apagados). Chaves, códigos de acesso e e-mails são apagados do texto, e o que você conversa não é registrado. Mesmo assim, olhe antes de mandar o arquivo para alguém.

Só uma cópia do Simão fica aberta por vez: abrir de novo traz a janela que já está aberta.

## Para quem for mexer no código
`.venv\Scripts\python -m pytest` e `.venv\Scripts\pyinstaller simao.spec`. Para testar uma mudança sem trocar a versão em uso: `.venv\Scripts\python ferramentas\compilar_homologacao.py`. Antes de publicar, leia a [política de desenvolvimento](docs/politica-de-desenvolvimento.md). Os avisos falados são regravados com `.venv\Scripts\python ferramentas\gerar_avisos.py`.

Ao lançar uma versão: mude o número em `simao/__init__.py` e `pyproject.toml`, descreva no `CHANGELOG.md`, salve no git e marque com `git tag vX.Y.Z`.
