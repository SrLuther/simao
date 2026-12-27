# Etapa 1 (Robustez): relatório de homologação

Etapa 1.1, consolidação · base: versão 0.6.0, ramificação `fase-1`

> **Situação: APROVADA pelo proprietário em 26/12/2026 e em produção desde 27/12/2026** (seção 11).
> As seções 1 a 10 registram a situação anterior aos testes do proprietário.

## 1. Resumo executivo

As pendências apontadas foram corrigidas e o executável de homologação está pronto para teste.

**A Etapa 1 ainda não deve ser aprovada.** A conversa ao vivo foi alterada e **nunca funcionou contra o Gemini com uma chave válida** depois das mudanças, nem na Etapa 1 nem na 1.1. Faltam os testes manuais da seção 8.

| | Antes da 1.1 | Depois |
|---|---|---|
| Testes automáticos | 354 aprovados | 462 aprovados, repetidos 3 vezes sem falha |
| Executável de teste | mudava o início automático | dados separados; não muda |

## 2. Correções

### 2.1. Tempo de execução (V4)
- Antes, a ação que passava do prazo seguia sozinha, e uma nova tentativa podia fazê-la duas vezes.
- Agora, ao estourar o prazo, o Simão pede o cancelamento e espera 1 s. **Só diz "cancelei" se a ação realmente parou antes de fazer algo.** Caso contrário, diz que continua em execução.
- Enquanto uma ação que altera algo está rodando, outra do mesmo tipo não começa.
- O que termina atrasado aparece na tela. Se o mesmo pedido for repetido em até 5 minutos, ele conta o resultado e não refaz.
- Consulta atrasada é descartada; não responde a outro pedido nem deixa links na resposta seguinte.
- A mesma proteção vale quando a conexão cai no meio de uma ação.

| Operação | Pode ser cancelada? |
|---|---|
| Notícias, Wikipédia, previsão, ler página | Sim, o resultado é descartado quando a chamada volta |
| Pesquisa no navegador | Sim, para de carregar |
| "Pensar" | Sim, não tenta o segundo provedor |
| Marcar e desmarcar | Só antes de gravar; a sincronização com o Google, depois de gravado, não |
| Ligar o acesso remoto | Só antes de iniciar o programa |
| Chamada de rede já em andamento | Não; segue até o limite dela |

**Defeito da Etapa 1 encontrado e corrigido:** "ligar o acesso remoto" tinha prazo de 30 s, mas espera até 2 minutos pela sua confirmação. O prazo agora é de 240 s.

### 2.2. Monitoramento de resposta (V2)
O que o Gemini transcreve passa a ser separado em quatro casos:

| Caso | Exemplo | Espera resposta? |
|---|---|---|
| Silêncio | nada transcrito | Não |
| Barulho | `<noise>`, "hmm", reticências, letras de outro alfabeto | Não, e não adia a espera em curso |
| Fala solta | "obrigado", "tá"; duas palavras sem som no microfone | Só se você insistir em até 15 s |
| Pedido | duas palavras ou mais, "sim", "não", números | Sim, 12 s |

O prazo de 12 s não mudou. Barulho também deixou de contar como "você falou" (antes liberava ações bloqueadas depois de ler a internet e adiava o encerramento por inatividade).

**Limite:** não há como saber se uma frase de televisão ao fundo é um pedido. E os exemplos de barulho são hipóteses: não foi observado o que o Gemini transcreve com o seu ambiente.

### 2.3. Avisos sonoros (V3)
| Aviso | Duração |
|---|---|
| reconectando / voltou / internet / cota | 4,7 / 3,9 / 4,7 / 3,7 s |
| chave / microfone / som / falha | 3,3 / 3,2 / 2,9 / 3,2 s |

- Frases encurtadas (a mais longa tinha 7 s com o microfone mudo).
- Formato 24 kHz, mono, 16 bits; volume parelho; sem estouro. Idênticos byte a byte dentro do executável.
- Um aviso que falha não deixa mais o microfone mudo nem interrompe a reconexão.

### 2.4. Interface
- Aviso de privacidade inteiro. Configurações rola, **Salvar** e **Cancelar** ficam sempre à vista e a janela cabe na tela.
- Conferido com fontes reais nas escalas 100, 125, 150, 175 e 200% (telas úteis de 1920×1032 a 960×516), temas claro e escuro. A escala foi forçada pelo Qt em um monitor 1920×1080, não mudada no Windows.

### 2.5. Segurança e registros
- O log **não grava mais a mensagem das exceções**, só o tipo, o código e onde ocorreu. A mensagem podia repetir o que foi conversado.
- Passou a apagar também senhas, campos de token em JSON, CPF, celular, nome de máquina do Tailscale e nome de usuário em caminhos.
- **Defeito da Etapa 1 encontrado e corrigido:** a limpeza de e-mail travava o programa por muito tempo em um texto longo sem espaços.
- Rotação testada: registro gigante é cortado em 4.000 caracteres; arquivo aberto por outro programa não derruba nem perde as linhas.
- Credenciais: a proteção do Windows (DPAPI) e o código do Google Agenda não foram alterados. As chaves de IA continuam sem criptografia em `config.json`, como antes.

### 2.6. Executável de homologação
Um arquivo `HOMOLOGACAO` ao lado do `.exe` faz com que ele:
- use `%APPDATA%\Simao-homologacao`, copiando na primeira vez só o `config.json` (com as chaves);
- não mude o início automático nem crie atalho;
- use perfil de navegador próprio e o título "Simão (homologação)".

Memória, agenda e Google Agenda começam vazios. O reconhecimento de voz baixado é compartilhado.

## 3. Regra permanente
Registrada em [politica-de-desenvolvimento.md](../politica-de-desenvolvimento.md) e apontada em `CLAUDE.md`.

## 4. Arquivos modificados (em relação à 0.6.0, somando as etapas 1 e 1.1)

| Situação | Arquivos |
|---|---|
| Novos na 1.1 | `simao/cancelamento.py`, `simao/voz/acoes.py`, `simao/voz/ruido.py`, `ferramentas/compilar_homologacao.py`, `docs/politica-de-desenvolvimento.md`, `CLAUDE.md`, este relatório |
| Novos na 1 | `simao/{chaves,falhas,instancia,registro}.py`, `simao/voz/avisos.py`, `ferramentas/gerar_avisos.py`, `assets/avisos/` |
| Alterados | `simao/{__main__,agenda,configuracao,conversa,ia,remoto}.py`, `simao/ui/{configuracoes,janela,navegador}.py`, `simao/voz/{escuta,natural,vivo}.py`, `iniciar.py` |
| Testes novos | `tests/test_{acoes,avisos,chaves,falhas,homologacao,instancia,privacidade_do_log,registro,robustez_vivo,ruido,tela_configuracoes}.py` |
| Documentação | `CHANGELOG.md`, `LEIAME.md`, `docs/PROJETO.md`, `docs/pendencias.md` |

Nenhuma dependência nova.

## 5. Evidências

### Reais (sem simulação)
| O que | Resultado |
|---|---|
| Oito avisos tocados no alto-falante | Tocaram pela duração do arquivo; o microfone captou cerca de 9 dB acima do ambiente |
| Microfone real durante o aviso "voltou" | 43 blocos mudos durante, 22 com som depois |
| Microfone real com aviso quebrado | 70 de 70 blocos com som |
| Cancelamento com o navegador real, endereço que não responde | Cancelou em 2,1 s; nada ficou rodando |
| Gemini e Nvidia com chave inventada | "Chave recusada"; a conversa ao vivo não insistiu |
| Executável final, com dados de teste | Abriu, gravou o log, Registro igual |
| Executável de homologação (antes do último ajuste do vigia) | Segunda cópia saiu; atalho, `config.json` real e `dist\Simao\Simao.exe` sem mudança |
| Autoteste do executável final | Aprovado |

### Simuladas (não comprovam o uso real)
Conversa ao vivo com servidor falso (reconexão, vigia, barulho, prazos, repetição); falta de rede imitada apontando para endereços inexistentes; agenda, acesso remoto e IA com peças falsas.

## 6. Riscos
- Ação presa que não pode ser cancelada bloqueia outras do mesmo tipo até fechar o Simão.
- Fala em outro alfabeto transcrita por engano é tratada como barulho; repetir não arma o vigia.
- O que for dito durante a reconexão ou durante um aviso se perde.
- O cancelamento de ação pedido pelo próprio servidor (quando você interrompe) não é tratado.
- A limpeza do log é por padrões: um segredo em formato desconhecido e não configurado pode passar.
- A homologação mantém uma segunda cópia das chaves em `%APPDATA%\Simao-homologacao`. Apague a pasta ao terminar.
- O prazo (V4) vale só na conversa ao vivo, como no escopo original; o texto depende dos limites de cada serviço.

## 7. Pendências remanescentes
| Pendência | Impede aprovar? |
|---|---|
| Conversa ao vivo não testada com o Gemini real | **Sim** |
| Queda de internet real não testada | **Sim** |
| Ruído real do ambiente não testado | **Sim** |
| Clareza e volume dos avisos não ouvidos por uma pessoa | **Sim** |
| Janela principal (1400×820) maior que telas em 150% ou mais; anterior à etapa 1 | A seu critério; fora do escopo |

## 8. Testes manuais
Feche o Simão em uso antes, para os dois não disputarem o microfone e o atalho Ctrl+Alt+S.

| # | Faça | Deve acontecer | Ok? |
|---|---|---|---|
| 1 | Configurações → **Testar** nas duas chaves | "Funcionando" | |
| 2 | **Conversar** e pergunte algo | Responde | |
| 3 | No meio, desligue a rede por 20 s | Aviso falado, volta sozinho, "Voltei. Pode repetir?" | |
| 4 | Desligue a rede e deixe 2 minutos | Desiste com o aviso de internet | |
| 5 | Fique calado 1 minuto, depois tussa, bata na mesa, ligue um ventilador | Não reconecta | |
| 6 | Deixe uma televisão ao fundo | Anote o que acontece | |
| 7 | Peça "ligar o acesso remoto" e espere 1 minuto antes de clicar (se instalado) | Não diz que demorou; liga ao clicar | |
| 8 | Peça para marcar um compromisso e depois "desmarca" | Funciona como antes | |
| 9 | Ouça os avisos em `assets\avisos` | Claros e em volume confortável | |
| 10 | Abra o `.exe` de novo com ele aberto | Só traz a janela | |
| 11 | Olhe `%APPDATA%\Simao-homologacao\simao.log` | Sem chaves nem o que foi dito | |
| 12 | Configurações na sua escala de tela | Nada cortado | |

## 9. Executável de homologação
`D:\DOC\Simao\build\homologacao\dist\Simao\Simao.exe` (pasta inteira, cerca de 870 MB)

SHA-256: `89329DF8E21EE7350C6E930EA9B00604262A251F5C024DE895CDADAF99BC88DC`

O executável anterior de teste (`build\etapa1`) foi apagado, porque mudava o início automático.

## 10. Parecer
**Pronta para homologação manual. Não homologada.** Não há falha conhecida nos testes automáticos, mas as quatro pendências marcadas acima impedem a aprovação. A Etapa 2 segue bloqueada.

## 11. Aprovação e consolidação

### Testes práticos do proprietário (26/12/2026), no executável de homologação
Resultado informado: **aprovado**, com conversa ao vivo com o Gemini, recuperação após perda de conexão,
comportamento diante de ruído ambiente, clareza dos avisos sonoros e funcionamento geral.

Isso resolve as quatro pendências da seção 7 que impediam a aprovação. O proprietário não informou o
resultado item a item da tabela da seção 8.

### Produção (27/12/2026)
| Item | Resultado |
|---|---|
| Executável | `D:\DOC\Simao\dist\Simao\Simao.exe`, o mesmo testado (`89329DF8…88DC`), sem o arquivo `HOMOLOGACAO` |
| Versão exibida | 0.6.0, sem número novo (mudar o número exigiria recompilar e testar de novo) |
| Backup da anterior | `D:\DOC\Simao\dist\Simao-backup-0.6.0-anterior-2026-12-26` (`263D1E6C…50CB`), 3339 arquivos conferidos por hash |
| Cópia | 3350 arquivos conferidos por hash contra a homologação |
| Autoteste | Aprovado |
| Abertura com dados temporários | Título "Simão"; log gravado |
| Início automático e atalho | Apontam para `dist\Simao\Simao.exe` |
| `config.json`, `memoria.json`, `agenda.json` | Sem alteração |
| Testes automáticos | 462 aprovados |

A inicialização junto com o Windows foi conferida pelo registro, não reiniciando o computador.

**Para voltar à versão anterior:** feche o Simão, renomeie `dist\Simao` e renomeie a pasta de backup para `Simao`.

A Etapa 2 continua bloqueada até autorização expressa. Nenhuma Release foi publicada.

