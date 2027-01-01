# Etapa 2A.1: falhas intermitentes e homologação final

> **Homologada pelo proprietário em 29/12/2026.** A declaração foi geral ("todas as anteriores estão
> homologadas"). O texto abaixo é o registro da época e mantém o que então não tinha sido testado.

Data: 27/12/2026. Ramificação `fase-1`, sobre o commit `57f2ef86cbe7a39f433f287507b54695cc2c7ef4`
(a 2A e a 2A.1 continuam sem commit).

## 1. Resumo executivo

- **D01 (memória):** causa **confirmada** e reproduzida com a Nvidia real. Corrigida.
- **D02 (raciocínio sem resposta):** **um defeito confirmado** (o modelo forte da Nvidia responde 404 para
  esta conta) e uma **explicação provável** para o silêncio observado (espera de vários minutos sem aviso).
  O episódio exato não pôde ser provado, porque o registro não guarda o conteúdo dos pedidos. Os dois pontos
  foram tratados, e todo pedido por texto passou a ter desfecho.
- Os dois defeitos **já existiam na Etapa 1**. O núcleo de ferramentas da 2A não os criou.
- 591 testes aprovados (536 anteriores, sem alteração, e 55 novos).
- Produção intacta. Sem commit, push, versão nova ou publicação.

**Parecer:** pronto para homologação manual, **ainda não para aprovação** (ver seção 15).

## 2. Evidências recebidas

| Defeito | Pedido | O que apareceu | O que se esperava |
|---|---|---|---|
| D01 | "Lembre que eu gosto de café." | "Hum, me perdi. Pode repetir?", com o fato gravado | Confirmação da gravação |
| D02 | "calcule 989/222*987-23*6%" (Nvidia) | "Essa merece miolo!…" e nada mais naquele momento | 4395,66 ou uma falha explicada |

## 3. Diagnóstico

### D01
A Nvidia, com a instrução real do Simão, devolveu em uma das repetições:

```json
{"acao": "lembrar", "termo": "", "quando": "", "periodo": "", "resposta": "", "lembrar": ["gosto de café"]}
```

`lembrar` não é uma ação do canal de texto (os fatos vêm no campo de mesmo nome). O programa gravava o fato,
não encontrava a ação e, com `resposta` vazia, mostrava "me perdi".

Outros problemas do mesmo tipo, achados na investigação:

| Problema | Como foi verificado |
|---|---|
| A Nvidia às vezes escolhe `marcar_compromisso` sem data: o fato não era gravado e o Simão perguntava o horário | Provedor real |
| Dado sensível recusado pela memória, mas o "Anotado!" do modelo aparecia | Leitura do código e teste |
| Memória desligada e o modelo dizendo que anotou | Leitura do código e teste |
| Falha de disco: o fato ficava só na memória do programa, e a nova tentativa o tratava como repetido | Leitura do código e teste |
| O mesmo na agenda ("Isso já está marcado" sem estar no disco) e no nome do usuário | Leitura do código e teste |

### D02

**Confirmado.** `nvidia/nemotron-3-ultra-550b-a55b` aparece na lista de modelos da conta, mas toda chamada
devolve `404 Function ... Not found for account`. O registro local mostra o mesmo erro desde 26/12, ainda na
Etapa 1.

**Confirmado.** Não havia limite total por pedido de texto nem aviso intermediário. Depois do recado, a
sequência possível era: modelo forte de um provedor (até 120 s), do outro (até 120 s), e então o modelo rápido
(até 45 s cada). Também não havia proteção para uma exceção fora do tratamento, nem para falha do som ao falar:
nos dois casos a janela ficava presa em "Pensando...".

**Hipótese provável.** O registro de 27/12 às 12:06:55 traz "Nvidia: modelo não encontrado; Gemini: demorou
demais para responder". É a assinatura de um pedido de raciocínio com a Nvidia preferida: cerca de dois
minutos de silêncio, seguidos do modelo rápido, que naquele dia estava lento (até 73 s medidos). Não há como
ligar essa linha ao pedido de cálculo com certeza.

**Confirmado, achado nos testes reais.** Na voz, o prazo do raciocínio é de 130 s. Com o primeiro provedor
mudo por 120 s, o segundo respondeu aos 139,8 s: no aplicativo, a resposta teria sido perdida.

## 4. Causas confirmadas e hipóteses

| Item | Situação |
|---|---|
| "Me perdi" depois de gravar (ação inventada, resposta vazia) | Confirmada |
| Modelo forte da Nvidia indisponível para a conta | Confirmada |
| Silêncio do D02 ter sido espera longa | **Hipótese**, compatível com o registro |
| Uma repetição em que "lembre que" ainda virou pergunta de horário, antes do último ajuste | **Não capturada** (30 novas repetições não a repetiram). Coberta a variante com data inválida e o aviso "não gravei nada novo" |

## 5. Comparação com a Etapa 1

Executado o código do commit `57f2ef8` com a resposta real da Nvidia: a tela mostra "Hum, me perdi" com o fato
gravado, e o modelo forte configurado é o mesmo que dá 404. A 2A só moveu o código de lugar nesses pontos.

## 6. Correções

**Memória e consistência**
- A ferramenta `lembrar` devolve o que de fato aconteceu: gravou, já sabia, recusou, memória desligada ou
  falha de disco. Texto e voz recebem essa resposta.
- Gravação sem resposta do modelo vira "Anotado! Vou me lembrar disso." ou "Isso eu já sabia".
- Falha de gravação é dita, e o resto do pedido continua.
- Falha depois de gravar avisa que o fato ficou guardado.
- "Lembre que…" sem data vai para a memória, e não para a agenda ("me lembre de…" continua na agenda).
- "Lembre que…" sem nenhum fato gravado acrescenta "(Não gravei nada novo na memória.)".
- Repetir com outra pontuação não duplica.
- Memória, agenda e nome voltam ao estado anterior se o disco falhar.

**Raciocínio e desfecho**
- Modelo forte da Nvidia trocado por `nemotron-3.5-super-vl-120b`, que o projeto já usava para imagens.
  Respondeu certo nos testes reais. **É um modelo menor que o anterior; a escolha pode ser revista.**
- Espera de cada modelo forte reduzida de 120 s para 90 s.
- Por texto: aviso "Ainda estou trabalhando" aos 60 s e desistência declarada aos 180 s, com pedido de
  cancelamento. Se o trabalho já tinha feito algo, a resposta atrasada é mostrada e identificada como tal.
- Pedido cancelado não grava, não age, não fala mais nada e não entra no histórico.
- Exceção inesperada ou falha do som não prende mais a janela.
- O registro local diz qual papel falhou (texto, pensador ou visão), sem conteúdo.

Nenhuma operação é repetida automaticamente. A troca de provedor e a queda para o modelo rápido já existiam.

## 7. Arquivos modificados na 2A.1

| Arquivo | Mudança |
|---|---|
| `simao/conversa.py` | Resultado real da memória, desfecho, cancelamento, estado por pedido |
| `simao/nucleo/basicas/pessoal.py` | Resultados de `lembrar`; nome volta se não salvar |
| `simao/memoria.py`, `simao/agenda.py` | Desfazem a alteração quando o disco falha |
| `simao/ia.py` | Modelo forte da Nvidia, 90 s, papel no registro |
| `simao/ui/janela.py` | Desfecho garantido, aviso de demora e limite |
| `tests/test_correcoes_2a1.py` | Novo |
| `CHANGELOG.md`, `docs/PROJETO.md`, `docs/nucleo-de-ferramentas.md` | Documentação |

A 2A.1 não acrescenta dependência, ferramenta, provedor nem permissão.

## 8. Testes adicionados (55)

| Exigência | Coberta |
|---|---|
| Memória gravada com resposta malformada | Sim |
| Memória gravada com falha posterior | Sim |
| Falha real de gravação (memória, agenda, nome) | Sim |
| Sem duplicação | Sim |
| Resposta vazia, tempo esgotado e exceção no raciocínio | Sim |
| Falha no fallback | Sim |
| Resultado não entregue à interface | Sim |
| Estado terminal | Sim |
| Nvidia e Gemini como preferidos | Sim |
| Conversa ao vivo | Resultado da ferramenta na voz; os testes anteriores da voz seguem aprovados |
| Cancelamento | Sim |

Os testes foram escritos antes de cada correção. Na primeira leva, a execução anterior à correção parou na
importação (faltavam as mensagens novas), então ela não demonstra cada teste falhando pelo comportamento; o
comportamento antigo foi demonstrado à parte (seções 3 e 5). Os testes do prazo da voz e da agenda foram
vistos falhando antes da correção.

## 9. Resultado completo

```
591 passed   (três execuções seguidas)
```
`flake8` sem avisos nos arquivos alterados e nos testes novos. Há 5 avisos antigos em arquivos não tocados.

## 10. Testes reais (com simulação nenhuma)

Feitos com as chaves da homologação, cotas gratuitas, memória e agenda em pasta temporária.

| Teste | Resultado no código final |
|---|---|
| "Lembre que eu gosto de café", Nvidia, pela janela, 8 vezes | 8 gravadas e confirmadas |
| O mesmo, Gemini, 3 vezes | 3 gravadas e confirmadas |
| Cálculo, Nvidia preferida | 4395,66, em 34 s |
| Cálculo, Gemini preferido (forte com erro 503) | 4395,66 pela Nvidia, em 27 s (outras execuções: 61 s e 155 s) |
| Cálculo pela ferramenta de voz, os dois preferidos | Respondeu (45 s e 115 s) |
| Memória pela ferramenta de voz | "ok" e recusa de dado sensível |

Nos testes da ferramenta de voz, o nome de usuário configurado foi enviado aos provedores dentro da
instrução, como o aplicativo faz no uso normal.

**Não feito:** abertura da janela do executável novo e conversa ao vivo com áudio (seção 12).

## 11. Riscos residuais

1. O modelo ainda pode afirmar algo que não fez em frases que não começam com "lembre que", e na conversa ao
   vivo pode dizer que anotou sem chamar a função.
2. "Lembre que preciso…" sem data, se o modelo o tratar como fato, vai para a memória em vez de perguntar o
   horário.
3. Com o Gemini preferido e o modelo forte dele mudo, a resposta levou até 155 s. Por texto cabe nos 180 s; na
   voz (130 s) ainda pode estourar, e nesse caso o Simão diz que cancelou.
4. Passados 180 s, uma resposta que só consultava é descartada, mesmo que chegue depois.
5. O cancelamento vale entre as etapas: a chamada de rede em andamento termina sozinha.
6. Serviços gratuitos instáveis: foram observados erros 503 e esperas longas nos dois provedores.
7. Quem tiver definido um modelo em `config.json` ("modelos") continua com ele.

## 12. Pendências

1. **Abrir o executável novo.** O Simão de teste da 2A estava aberto, e o programa só permite uma cópia.
   Não o fechei.
2. Homologação manual do proprietário, incluindo a conversa ao vivo.
3. Aprovação conjunta da 2A e da 2A.1.

## 13. Executável

`D:\DOC\Simao\build\etapa2a1\dist\Simao\Simao.exe`

- SHA-256: `9a9c629b8f837924550437429f16a7a60ce93cc57b41d945ee4a481772ec166c`
- Autoteste: aprovado. Contém o marcador `HOMOLOGACAO` (usa `%APPDATA%\Simao-homologacao`).
- Produção intacta: `dist\Simao\Simao.exe`,
  SHA-256 `89329df8e21ee7350c6e930ea9b00604262a251f5c024de895cdadaf99bc88dc`; o início automático continua
  apontando para ele.

## 14. Roteiro de homologação

**Antes:** feche o Simão que estiver aberto. Se ele continuar aberto, o executável novo só traz a janela antiga.

1. Abra o executável da seção 13 e confira o título "Simão (homologação)".
2. Com a Nvidia preferida, escreva "Lembre que eu gosto de café" umas cinco vezes. Deve sempre confirmar ou
   dizer que já sabia, e a memória deve ter um registro só.
3. Peça "calcule 989/222*987-23*6%". Resultado esperado: 4395,66.
4. Repita 2 e 3 com o Gemini preferido.
5. "Lembre que a senha do wifi é 1234": deve dizer que não guarda.
6. Desligue a memória em Configurações e peça para lembrar algo: deve dizer que está desligada.
7. "Marque dentista amanhã às 10" e "me lembre de ligar amanhã às 9": a agenda deve funcionar como antes.
8. Na conversa ao vivo, peça a mesma conta e peça para lembrar um fato. Confira a memória.
9. Desligue a internet e peça a conta: deve aparecer a falha, e a tela deve ficar livre.

## 15. Parecer técnico

O D01 está corrigido e verificado com os provedores reais. No D02, o defeito confirmado está corrigido, e nos
cenários testados nenhum pedido fica sem desfecho; a causa do episódio observado continua sendo hipótese.

**A etapa não deve ser aprovada antes de** o executável ser aberto e o roteiro da seção 14 ser cumprido. O
risco 1 da seção 11 permanece: o programa não consegue conferir toda frase que o modelo diz.

A Etapa 2B não foi iniciada.
