# Etapa 2B.2: autonomia supervisionada

Data: 29/12/2026. Ramificação `fase-1`, sobre o commit `57f2ef8` (2A a 2B.2 continuam sem commit).
Começada depois de você aprovar a 2B.1.

## 1. Parecer

**Pronta para a sua homologação, não aprovada.** Níveis, tarefas, controles e retomada funcionam nos testes
e na janela real. Duas partes da especificação ficaram **menores do que o pedido**:

- **Nível 4 (proativo):** roda rotinas autorizadas. **Não identifica necessidades nem recomenda nada por
  conta própria.**
- **Módulos (seção 16):** só avaliação de um manifesto e autorizações separadas, sem tela. **Não pesquisa,
  não baixa, não instala e não executa nada.** Escolher de onde os módulos viriam é decisão sua.

A 2B.3 não foi iniciada.

## 2. O que mudou para você

- **Configurações → Permissões e segurança → Autonomia:** cinco níveis. O padrão é o 3, que se comporta
  como antes.
- **Tarefas:** escreva `tarefa: ...` (ou `nova tarefa ...`, `planeje a tarefa ...`). O Simão mostra o plano,
  pede aprovação e executa. "Planeje minha semana" continua sendo uma pergunta comum.
- **Botão Tarefas:** plano, motivo de cada passo, resultado, e os botões Continuar, Pausar, Interromper,
  Cancelar, Já foi feito, Pode refazer, Repetir todo dia e Parar de repetir.
- **Pela conversa:** "como está a tarefa", "pausar a tarefa", "continuar a tarefa", "cancelar a tarefa".

| Nível | Ação com efeito avulsa | Plano de tarefa | Rotinas |
|---|---|---|---|
| 1 Consultivo | recusa | só mostra, não executa | não |
| 2 Assistido | pergunta antes de cada uma | aprova o plano e cada passo com efeito | não |
| 3 Operacional | dentro das permissões | aprova o plano uma vez | não |
| 4 Proativo | como o 3 | como o 3 | sim |
| 5 Autônomo | como o 3 | sem aprovação prévia | sim |

Em todos, as permissões da 2B.1 continuam valendo, e risco alto sempre pede confirmação. No nível 1 ainda
funcionam as consultas, a memória e o nome, que são dados do próprio Simão, e o desligamento do acesso
remoto.

## 3. Arquitetura e decisões

| Arquivo | Papel |
|---|---|
| `simao/nucleo/tarefas.py` (novo) | plano, execução, controles, retomada, rotinas |
| `simao/nucleo/modulos.py` (novo) | avaliação de manifesto e autorizações |
| `simao/ui/tarefas.py` (novo) | janela de tarefas |
| `simao/nucleo/seguranca.py` | níveis, permissão "durante esta tarefa", tarefa e erro no histórico |
| `contrato.py`, `catalogo.py`, `basicas/` | marca de ação interna e conferência do efeito |
| `conversa.py`, `ui/permissoes.py`, `ui/janela.py`, `__main__.py` | pedido pela conversa e ligação |
| `tests/test_autonomia.py`, `tests/test_tarefas_tela.py` (novos) | testes |

Decisões:

- **O plano fixa os parâmetros.** O que um passo lê não muda o que os seguintes fazem, então texto vindo de
  fora não redireciona uma ação. O preço: um passo não usa o resultado de outro.
- **O modelo não confirma por você:** `confirmado` é retirado de todo plano. Ligar o acesso remoto só entra
  se o seu pedido falar nele.
- **Plano com um passo inválido é recusado inteiro.** No máximo 8 passos, uma tarefa por vez.
- **Evidência:** onde dá, o efeito é conferido (agenda, memória, nome, acesso remoto). Se a conferência
  nega, o passo é "falhou", mesmo que a ferramenta tenha respondido sem erro. Abrir pasta e pesquisar não
  têm como conferir.
- **Retomada:** `tarefas.json` é gravado antes e depois de cada passo. Um passo que ficou no meio vira
  "indeterminada": é conferido antes de qualquer repetição, e, sem conferência, espera você dizer. Nada
  recomeça sozinho ao abrir.
- **Rotina:** só de tarefa concluída e sem risco alto; uma vez por dia, com o Simão aberto, até 10 minutos
  depois da hora; nunca abre pergunta (o que precisaria dela fica bloqueado).
- A instrução normal do texto e as declarações da voz não mudaram (os testes de contrato continuam iguais).
  O planejamento usa um pedido à parte aos provedores que já existem.

Sem dependências novas. Custo: R$ 0,00.

## 4. Privacidade

- `tarefas.json` fica só no computador e guarda o objetivo, os parâmetros e até 300 caracteres de cada
  resultado (compromissos, por exemplo). Guarda as últimas 30 tarefas.
- Objetivo ou parâmetro com senha ou número de documento é recusado. Datas não contam como documento.
- O histórico de autorizações continua sem objetivo, parâmetros e resultados.
- Nenhuma telemetria.

## 5. Testes

### Automatizados (modelo, voz e janela simulados)

- Antes: 693. Depois: **754** (61 novos), em três rodadas seguidas. Nenhum teste anterior foi alterado nem
  removido nesta subetapa.
- `flake8`: só os 4 avisos antigos.
- Os testes novos foram vistos falhando antes do código.

### Janela real, com os provedores reais

| Cenário | Resultado |
|---|---|
| Nível 3, recusar o plano | nada marcado, tarefa cancelada |
| Nível 3, aprovar | marcou, conferiu na agenda, listou |
| Nível 1, abrir pasta e pedir tarefa | recusou a pasta; só sugeriu o plano |
| Nível 2, ação avulsa, negar | perguntou; nada marcado |
| Fechar com o plano esperando aprovação | voltou "pausada"; Continuar pediu aprovação de novo |
| Rotina no nível 4 | disparou no minuto marcado e não duplicou o compromisso |

A primeira rodada dos cenários foi no executável anterior a três correções de apresentação (data no plano,
"Falta" em tarefa cancelada e botões desligados sem diferença visual). O executável final foi aberto e
conferido com uma tarefa completa. Os níveis 1, 2 e 4 foram escolhidos gravando o arquivo de permissões: a
automação não consegue selecionar um item na caixa de autonomia.

Os dados de homologação foram devolvidos ao estado anterior. A produção não mudou.

### Segunda rodada na janela real (29/12/2026, à noite)

Mesmo executável. Suíte repetida: 754 passando; `flake8` só com os 4 avisos antigos.

| Cenário | Resultado |
|---|---|
| Escolher os cinco níveis por clique (cliques enviados à janela) | gravado e exibido de novo ao reabrir a tela |
| Nível 3, aprovar e recusar plano | aprovado: 2 de 2 passos; recusado: nada marcado |
| Níveis 1 e 2, abrir Downloads | 1 recusou (e só sugeriu o plano); 2 perguntou, e negar não abriu |
| Encerrar o Simão com a pergunta aberta | voltou "pausada"; Continuar pediu aprovação; marcou |
| Rotina no nível 4 | disparou no minuto, sem pergunta e sem duplicar; "Parar de repetir" limpou |
| Pausar e Continuar no meio da execução | parou depois do passo em curso; Continuar retomou |
| Cancelar no meio | nenhum passo concluído; tarefa cancelada |
| Interromper no meio | passo em curso cancelado; tarefa pausada |

Os dados de homologação foram devolvidos ao estado anterior e a produção não mudou.

**Defeito encontrado e corrigido** (com a sua autorização): a janela de tarefas é reaproveitada e mantém a seleção antiga. Uma tarefa
nova entra no topo da lista, a rolagem acompanha a seleção antiga, e a nova fica acima da área visível.
Pausar, Interromper e Cancelar aparecem desligados até você rolar e escolher a tarefa nova. Os testes de
pausar e cancelar acima foram feitos abrindo a janela depois de começar a tarefa. Comandos pela conversa não
passam por essa janela (não repetidos nesta rodada).

Correção em `simao/ui/tarefas.py`: a tarefa que chega, ou que volta a andar, passa a ser a mostrada; fora disso
vale a sua escolha. Três testes novos (dois vistos falhando antes), **757 passando**, `flake8` com os mesmos 4
avisos. No novo executável, o cenário foi repetido: com uma tarefa antiga escolhida, a nova apareceu no topo,
selecionada, com Pausar, Interromper e Cancelar ligados.

**Observado, anterior à 2B.2:** depois de umas seis consultas seguidas, a Wikipédia responde 429 (espera de
44 s) e os passos seguintes falham com "Não consegui consultar a Wikipédia". `fontes.py` não foi alterado
nesta subetapa.

### Terceira rodada, no executável corrigido (29/12/2026)

Roteiro inteiro repetido: cinco níveis por clique, aprovar e recusar, níveis 1 e 2, retomada depois de
encerrar, rotina, e **pausar, continuar e cancelar pela conversa** com tarefa em andamento. Tudo passou. A única
falha de passo foi o limite 429 da Wikipédia. Dados de homologação devolvidos; produção inalterada.

**Decisão do proprietário (29/12/2026):** prosseguir para a 2B.3. Os dois testes por voz (níveis na conversa ao
vivo e criar tarefa falando) não foram feitos por mim nem relatados por ele; continuam a conferir.

### Não testado

- Níveis de autonomia na conversa ao vivo com áudio.
- Acesso remoto dentro de uma tarefa.
- Criar tarefa falando, pelo chamado "Simão" ("nova tarefa ...").
- Escolher o nível com o mouse físico (só com cliques enviados à janela).

## 6. Limitações e riscos residuais

- Tarefa não é criada na conversa ao vivo, só por texto ou pelo chamado "Simão".
- Resultado de consulta (notícias, Wikipédia, pesquisa) aparece cru e cortado em 300 caracteres na janela
  de tarefas, sem o resumo falado que a conversa normal faz.
- A aprovação do plano expira em 150 s, e a tarefa fica cancelada.
- Interromper só para um passo que aceita parar; os outros terminam.
- `tarefas.json` e `permissoes.json` podem ser editados por outro programa do seu usuário.
- No log de homologação há um `PortAudioError` na escuta, hoje às 08:38, durante o seu teste da 2B.1. Um
  igual apareceu à 01:14, no executável da 2A.2, antes de existirem permissões. A causa não foi
  investigada.

## 7. Entrega

`D:\DOC\Simao\build\etapa2b2\dist\Simao\Simao.exe`

SHA-256: `84b34e6c52e8a6c962f6c124ac3ab9c41b67ca6e742a39f47f2e8d47cd36f87d`

Os fontes da 2B.1 estão em `build\etapa2b1\fontes\fontes_2b1.tar`. Evidências em `build\etapa2b2\evidencias`.

## 8. Roteiro de homologação

1. Em Permissões, escolha com o mouse cada nível e confira que fica gravado ao reabrir.
2. No nível 3, escreva `tarefa: marque um teste para amanhã às 10h e me diga o que tenho marcado`. Aprove.
3. Peça outra e recuse.
4. No nível 1, peça para abrir Downloads: deve recusar. No nível 2, deve perguntar antes.
5. Peça uma tarefa, feche o Simão com a pergunta aberta, reabra e use Continuar.
6. No botão Tarefas, use "Repetir todo dia" para daqui a 2 minutos, no nível 4.
7. Na conversa ao vivo, no nível 2, peça para marcar um compromisso: deve perguntar na tela.
8. Desmarque os compromissos de teste.
