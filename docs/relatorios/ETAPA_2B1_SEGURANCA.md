# Etapa 2B.1: segurança e permissões

Data: 29/12/2026. Ramificação `fase-1`, sobre o commit `57f2ef8`. Sem commit, push, versão nova (segue
0.6.0), publicação ou mudança na produção.

> **Teste do proprietário em 29/12/2026:** depois de abrir o executável de homologação, informou "tudo deu
> certo", sem detalhar item por item.
>
> **Aprovada pelo proprietário em 29/12/2026**, com autorização para começar a 2B.2.

## 1. Parecer

**Pronta para a sua homologação, não aprovada.** A política está aplicada a todas as ferramentas, os
testes passam e a janela foi exercitada. Faltam os testes da seção 9. A 2B.2 não foi iniciada.

**Pré-requisito:** a especificação (seção 2) pede etapas anteriores aprovadas. A 2B.1 foi construída
antes da homologação da 2A.2, por ordem sua. Em 29/12/2026, depois da entrega, você declarou
homologadas todas as etapas anteriores.

Para separar as etapas sem commit, os fontes da 2A.2 foram guardados em
`build\etapa2a2\fontes\fontes_2a2.tar`.

## 2. O que mudou para quem usa

- Abrir uma pasta fora de Downloads, Documentos, Área de Trabalho, Imagens, Músicas e Vídeos agora **pede
  autorização**. Antes abria direto.
- A pergunta mostra permissão, finalidade, pasta real, o que vai acontecer e o risco. Respostas: só esta
  vez, até fechar o Simão, durante esta tarefa, sempre, negar e negar sempre. Fechar a janela é negar.
- Em Configurações há o botão **Permissões e segurança**, com permissões, pastas, ferramentas e
  histórico. Tudo vale na hora.
- O resto continua como antes com os padrões.

## 3. Arquitetura

| Arquivo | Papel |
|---|---|
| `simao/nucleo/seguranca.py` (novo) | A política: permissões, pastas, pergunta, revogação, histórico |
| `simao/nucleo/catalogo.py` | Toda execução passa pela política; identificador e estado em cada resultado |
| `simao/ui/permissoes.py` (novo) | Pergunta de autorização e Central |

Nenhuma ferramenta nem modelo altera permissões: só a tela. Sem tela para perguntar, o que precisaria de
autorização é negado. A política fica em `permissoes.json`, na pasta de dados do Simão.

### Padrões

| Permissão | Padrão | Quem usa hoje |
|---|---|---|
| Ler arquivos e abrir pastas | Perguntar (pastas pessoais liberadas) | abrir pasta |
| Abrir programas | Permitir | abrir pasta, acesso remoto |
| Consultar a internet | Permitir | notícias, previsão, Wikipédia, Google |
| Acesso remoto | Permitir (ligar ainda confirma na tela) | ligar e consultar o acesso remoto |
| Capturar a página do navegador | Permitir | ler a página (sem ela, lê só o texto) |
| Microfone | Permitir | chamado "Simão", botão Falar, conversa ao vivo |
| Alterar configurações | Permitir | mudar como quer ser chamado |
| Criar, alterar, apagar e mover arquivos; comandos; área de transferência; módulos | **Negar** | **nada** |

Desligar o acesso remoto nunca é bloqueado.

### Risco e estados

R0 a R4. R3 sem confirmação própria pergunta sempre, só para aquela vez; R4 nunca roda. Nenhuma
ferramenta atual é R4. "Desmarcar compromisso" passou de alto para R2: dá para marcar de novo, e o que vem
do Google já é confirmado na conversa.

Os 11 estados da especificação existem. "Planejada" e "parcialmente concluída" só terão uso com o
gerenciador de tarefas (2B.2).

## 4. Proteções

- Caminhos são resolvidos antes de conferir: `..`, ponto de junção e atalho simbólico não escapam. A ação
  usa o destino conferido.
- Negação vence liberação. Pastas de rede são bloqueadas.
- Revogar apaga o que foi dado na sessão; uma pergunta aberta não revalida o que foi retirado.
- Arquivo de permissões ilegível: **tudo negado** até "Restaurar padrões".
- O histórico guarda 200 entradas, sem parâmetros nem resultados. Guarda o caminho das pastas, só neste
  computador.
- "Não achei a pasta" e "o Windows não deixou" deixaram de contar como ação concluída. O mesmo para o
  acesso remoto que não ligou ou não desligou.
- A espera pela sua resposta não gasta o prazo da ação na conversa ao vivo. A pergunta vale 150 s e
  depois conta como não.

## 5. Testes automatizados

- **693 aprovados**: 640 anteriores e 53 novos (`test_seguranca.py`, `test_permissoes_tela.py`).
- 3 rodadas seguidas, todas com 693.
- `flake8`: 4 avisos antigos, em arquivos não tocados.
- **Um teste existente mudou:** `test_autorizacao_e_o_ponto_da_etapa_2b` esperava que uma ferramenta de
  risco alto rodasse sem política. Agora espera a recusa. Nenhum teste foi removido.

## 6. Testes na janela do executável (provedores reais)

| Teste | Resultado |
|---|---|
| Abrir pasta fora das pessoais | Pergunta apareceu completa; "Negar" não abriu |
| "Até fechar o Simão" e repetir | Abriu no RustyFiles; a segunda vez não perguntou |
| Central | Abriu; internet e microfone negados por ela |
| Notícias com internet negada | Recusadas com explicação |
| Botão Falar com microfone negado | "O microfone não está autorizado" |
| Histórico | Mostra pedido, decisão e pasta |

A primeira rodada achou um erro meu no histórico (negativa sem permissão e decisão; concluída com a
permissão errada). Foi reproduzido em teste, corrigido, e conferido no executável recompilado. Os testes
de abrir, central e revogação são da compilação anterior a essa correção, que só mudou o histórico e o
texto da recusa. As duas janelas do RustyFiles abertas pelo teste foram fechadas.

## 7. Executável

`D:\DOC\Simao\build\etapa2b1\dist\Simao\Simao.exe`

- SHA-256: `c8abc2881eac57fa389059b49033a5c420dcd21213a8c35e5df5955ceb59d4cc`
- Autoteste aprovado, com o marcador `HOMOLOGACAO`. Aviso de compilação: `tzdata`, não usado.
- Produção intacta: `89329df8…`; dados de produção com os mesmos hashes.

## 8. Limites e riscos residuais

1. **As permissões valem para o que a IA pede.** Ficam fora: os provedores de IA, a voz natural, a
   sincronização com o Google Agenda, a previsão no painel lateral, o navegador que você usa e os botões
   de instalar em Configurações.
2. Não há ferramenta que crie, altere, apague ou mova arquivos, nem que rode comandos. Essas permissões só
   foram testadas com ferramentas de teste. Criá-las é ampliar o escopo e depende de você.
3. Agenda e memória não são das 14 permissões: são bloqueadas na aba Ferramentas (a memória tem também a
   opção própria).
4. Na agenda, "concluída" quer dizer que a ferramenta rodou; ela pode ter só perguntado o horário.
5. "Durante esta tarefa" vale pelo pedido em andamento até existirem tarefas (2B.2).
6. `permissoes.json` é um arquivo comum do seu usuário: outro programa seu pode alterá-lo.
7. A proteção contra instruções em texto externo é a das etapas anteriores. A parte de OCR vem com o
   overlay (2B.3).

## 9. Roteiro de homologação manual

1. Pedir "abra a pasta" de um diretório seu fora das pastas pessoais: negar, depois permitir.
2. Pedir a mesma coisa **por voz**, na conversa ao vivo: a pergunta aparece na tela; responder e ouvir o
   resultado. Não testado.
3. Revogar o microfone com o chamado "Simão" ligado e confirmar que ele para de ouvir. Só simulado.
4. Revogar o microfone durante uma conversa ao vivo. Não testado.
5. Ligar e desligar o acesso remoto. Não testado.
6. Abrir a Central, bloquear uma ferramenta, pedir, e restaurar os padrões.
