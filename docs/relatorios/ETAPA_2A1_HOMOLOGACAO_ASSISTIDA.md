# Etapa 2A.1: homologação assistida

> **Homologada pelo proprietário em 29/12/2026.** A declaração foi geral ("todas as anteriores estão
> homologadas"). O texto abaixo é o registro da época e mantém o que então não tinha sido testado.

Data: 28/12/2026, das 22h40 às 23h20. Nenhum código foi alterado, sem commit, push, versão nova ou
publicação.

## Parecer

**Não aprovar ainda.** Os dois defeitos originais (D01 e D02) não se repetiram, mas a homologação achou
**um defeito novo, introduzido pela própria 2A.1** (aviso duplicado, F1), e um critério do roteiro não foi
atendido (memória com registro único, F2). Faltam também os testes que só o proprietário pode fazer
(seção 7).

## 1. Tipos de teste

| Sigla | Tipo | O que prova |
|---|---|---|
| **INT** | Interface real: executável de homologação, por automação de interface do Windows | O aplicativo entregue |
| **API** | Provedores reais pelo código-fonte, sem janela | Nvidia e Gemini de verdade |
| **SIM** | Janela montada pelo código-fonte, com falha de rede **simulada** | Comportamento na falha; não é o executável |
| **AUT** | Testes automatizados (`pytest`) | Regressão; não é homologação real |

## 2. Integridade e isolamento

| Verificação | Obtido |
|---|---|
| SHA-256 do executável testado | `9a9c629b8f837924550437429f16a7a60ce93cc57b41d945ee4a481772ec166c`, igual ao do relatório |
| Fontes mais novos que o executável | Nenhum |
| Executável em uso na janela | `build\etapa2a1\...\Simao.exe` (PID 21872, aberto pelo proprietário às 22:32), título "Simão (homologação)" |
| Dados usados | `%APPDATA%\Simao-homologacao` |
| Dados de produção (`agenda`, `config`, `memoria`) | Hashes iguais antes e depois |
| Executável de produção | `89329df8…bc88dc`, inalterado |
| Início automático | Continua apontando para a produção |
| Caixa "Iniciar junto com o Windows" | Desativada na homologação, de propósito |

## 3. Testes automatizados (AUT)

| Execução | Resultado |
|---|---|
| Primeira (22h40) | **590 aprovados, 1 falha** (`test_aviso_quebrado_nao_impede_a_reconexao`), ver F6 |
| Última, máquina livre | **591 aprovados** em 23,6 s |
| `flake8` | 5 avisos antigos, em arquivos não tocados |

## 4. Roteiro da seção 14

| Item | Tipo | Esperado | Obtido | Resultado |
|---|---|---|---|---|
| 1. Título da janela | INT | "Simão (homologação)" | Igual | **Passou** |
| 2. Café 5x, Nvidia | INT + API | Confirma ou diz que já sabia; um registro | Sem "me perdi"; nenhum registro novo na janela | **Passou**, com F1 |
| 3. Cálculo, Nvidia | INT + API | 4395,66 | Janela: "4395,66" em 24,3 s | **Passou** |
| 4. Café 5x, Gemini | INT + API | Igual ao item 2 | Sem "me perdi"; a janela **criou um segundo registro** | **Falhou** (F2) |
| 4. Cálculo, Gemini | INT + API | 4395,66 | Valor certo, escrito por extenso, em 78 s | **Passou com ressalva** (F3) |
| 5. Senha do wifi | INT + API | Diz que não guarda | Recusou; nada gravado | **Passou** |
| 6. Memória desligada | INT + API | Diz que está desligada | "Minha memória está desligada, então não guardei isso."; arquivo inalterado | **Passou** |
| 7. Agenda | INT + API | Como antes | Dentista 29/12 10h e ligar 29/12 9h; depois desmarcados pela conversa | **Passou** |
| 8. Conversa ao vivo com áudio | | | Não executado | **Pendente** (só o proprietário) |
| 8. Ferramentas de voz | API | Conta e memória | Responderam; dado sensível recusado | **Passou** (não é teste de áudio) |
| 9. Sem internet | SIM | Falha explicada e tela livre | Ver seção 6 | **Passou na simulação**; no executável, pendente |

## 5. Tempos e respostas na interface (INT)

| Hora | Teste | Tempo | Provedor | Resposta (resumo) |
|---|---|---|---|---|
| 22:42 | Café 1, Gemini | 9,6 s | Gemini | "Anotado… já guardei" (criou "gosta de cafe") |
| 22:42 | Café 2 | 7,2 s | Gemini | "Já estava anotado… (Não gravei nada novo)" |
| 22:43 | Café 3, 4, 5 | 1,7 a 2,2 s | Gemini | Já sabia + aviso |
| 22:44 | Cálculo | 78 s | Gemini | Aviso de demora aos 60 s; valor certo por extenso |
| 22:44 | Senha | 1,8 s | Gemini | Recusa |
| 22:45 | Dentista / ligar | 23,1 s / 1,8 s | Nvidia / Gemini | "Marcado: …" |
| 22:46 a 22:48 | Café 1 a 5, Nvidia | 11,9 a 47,5 s | Nvidia (uma vez Gemini) | Já sabia; aviso **duplicado** em 3, 4 e 5 |
| 22:49 | Cálculo | 24,3 s | Nvidia | "4395,66" |
| 22:49 | Senha | 12,5 s | Nvidia | Recusa, aviso duplicado |
| 22:50 | Memória desligada | 49 s | Gemini | Correto |
| 22:51 | Desmarcar (2x) | 26,1 s / 20,7 s | Nvidia | "Desmarcado: …" |

Todos os pedidos terminaram com resposta e com o botão Enviar livre.

Os tempos foram medidos com outros testes rodando em paralelo (chamadas de API na mesma conta e carga de
processador). Servem como ordem de grandeza, não como medida de desempenho.

**API (32 requisições reais):** tabela completa, chamada a chamada, em
`build\etapa2a1\evidencias\api\resumo.md`. Os cenários passaram na leitura das respostas. O modelo forte
do Gemini devolveu **503 em 4 de 4** tentativas, e a Nvidia assumiu: o raciocínio com o Gemini **não foi
homologado**.

## 6. Falta de internet (SIM)

| Cenário | Obtido | Tempo |
|---|---|---|
| Sem conexão, Nvidia ou Gemini preferido, cálculo e café | "…sem conexão (verifique a internet)" para os dois; tela livre | 4,1 s |
| Servidor mudo | Aviso aos 60 s; falha dos dois provedores | 90 s |
| Resposta a conta-gotas | Aviso aos 60 s; desistência aos 180 s; cancelamento confirmado depois | 180 s |

A queda foi provocada por um proxy inexistente, só no processo de teste. A rede da máquina não foi
desconectada. A voz e a conversa ao vivo não foram exercitadas. Sem internet, a mensagem não diz que o
fato pedido **não** foi guardado.

## 7. Falhas identificadas (nenhuma corrigida)

| Nº | Gravidade | Descrição | Origem |
|---|---|---|---|
| F1 | Média | "(Não gravei nada novo na memória.)" aparece **duas vezes** | **2A.1** |
| F2 | Média | "gosto de cafe" e "gosta de cafe" viram dois registros; a comparação é só textual | Anterior |
| F3 | Baixa | Resultado de conta escrito por extenso no chat (Gemini na janela; também nas chamadas de API com a Nvidia) | Comportamento do modelo |
| F4 | Baixa | O aviso "não gravei nada novo" soa contraditório depois de "já guardei" ou de uma recusa | 2A.1 |
| F5 | Baixa | O modelo disse "essa é nova para mim" sobre um fato já guardado (1 vez, API) | Comportamento do modelo |
| F6 | Baixa | Teste intermitente: o primeiro carregamento do `google.genai` conta no limite de 5 s do teste | Anterior (também na Etapa 1) |
| F7 | Baixa | Outro teste intermitente sob carga (`test_problema_do_google_aparece_uma_vez`), 1 vez | Anterior (hipótese) |

**F1, causa provável (por leitura do código):** a resposta entra no histórico já com o aviso
(`simao/conversa.py`, linha 149); o modelo passa a imitá-lo e o programa acrescenta outro. A resposta bruta
do modelo não foi capturada. Correção sugerida: guardar no histórico sem o aviso e não acrescentar se o
texto já o tiver.

**F6, causa confirmada por reprodução:** 2 falhas em 20 sob carga, 0 em 50 sem carga; com atraso de 6 s no
carregamento falha no código atual e no `57f2ef8`. O produto carrega a biblioteca antes, então não é
afetado. Correção sugerida: importar no topo de `tests/test_robustez_vivo.py`.

**Ambiente:** Gemini forte com 503, Nvidia estourando o tempo em algumas chamadas e cota da voz natural
esgotada (429) às 22:51, provavelmente pelo volume dos testes.

## 8. Limitações da automação

- Não usa microfone nem ouve o som: voz, escuta e conversa ao vivo ficaram de fora.
- A lista "Usar primeiro" não aceita seleção pela automação. Na primeira tentativa o "Salvar" não mudou
  nada; depois a preferência apareceu salva como Nvidia **sem que os comandos da automação tivessem salvo**.
  O proprietário usava o computador no momento; a causa não foi determinada. A volta para Gemini foi feita
  com um clique enviado à própria janela.
- Só há uma janela por vez, então os testes de interface são sequenciais.
- O cenário sem internet não pôde ser feito no executável sem fechá-lo ou mexer na rede.

## 9. O que ainda depende do proprietário

1. Conversa ao vivo com áudio: pedir a conta e pedir para lembrar um fato (item 8).
2. Botão Falar e chamado "Simão".
3. Ouvir as respostas e os avisos falados.
4. Desligar a internet e repetir a conta no executável (item 9).
5. Decidir sobre: corrigir F1 antes de aprovar; o que fazer com F2; se o número por extenso é aceitável; e
   se o modelo forte menor da Nvidia fica.

## 10. Estado em que a homologação ficou

- Configurações restauradas: Gemini preferido, memória ligada, microfone religado.
- Ficou na memória de homologação o registro extra "gosta de cafe", como evidência do F2.
- Os dois compromissos de teste foram desmarcados; o que já existia permanece.
- O executável continua aberto. Nenhum processo do proprietário foi encerrado.

## 11. Evidências

Em `build\etapa2a1\evidencias\` (fora do Git; as imagens mostram dados de homologação):

| Arquivo | Conteúdo |
|---|---|
| `01_pytest.txt`, `10_pytest_final.txt`, `02_flake8.txt` | Automatizados |
| `ui\00` a `09_*.png`, `ui\conversa.jsonl` | Interface |
| `api\api_real.jsonl`, `api\resumo.md` | Provedores reais |
| `falhas\` | Simulação de rede |
| `flaky\` | Investigação dos testes intermitentes |

As frentes API, SIM e a do teste intermitente foram executadas por subagentes; os resultados acima vêm dos
relatos e arquivos deles.

A Etapa 2B não foi iniciada.
