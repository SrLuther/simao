# Etapa 2A.2: estabilização final

> **Homologada pelo proprietário em 29/12/2026.** A declaração foi geral ("todas as anteriores estão
> homologadas"). O texto abaixo é o registro da época e mantém o que então não tinha sido testado.

Data: 28/12/2026. Ramificação `fase-1`, sobre o commit `57f2ef8` (2A, 2A.1 e 2A.2 continuam sem commit).
Sem push, versão nova, publicação ou mudança na produção.

## 1. Parecer

**Falta só a homologação humana (seção 9).** As correções passaram nos testes automatizados, nos
provedores reais e na janela do executável novo (seção 5.1, em 29/12/2026).

## 2. Causas

| Nº | Causa | Situação |
|---|---|---|
| F1 | A resposta entrava no histórico com o aviso do programa; o modelo o imitava e o programa acrescentava outro | Confirmada por leitura do código e reproduzida em teste; a resposta bruta do modelo que duplicou não foi capturada |
| F2 | A repetição era comparada só pelo texto | Confirmada |
| F3 | Nada pedia algarismos ao modelo, que se prepara para leitura em voz alta | Confirmada quanto à falta de instrução |
| F4, F5 | Quando nada novo era gravado, a frase do modelo continuava na tela | Confirmada |
| F6 | O primeiro carregamento de `google.genai` contava no prazo de 5 s do teste | Confirmada: com 6 s de atraso falhava (7,0 s); depois da correção passa |
| F7 | A segunda sincronização era ignorada com a primeira ainda em andamento | Confirmada: falha forçada antes, passa depois |
| Eco na conversa ao vivo | Opção "interromper falando" ligada, sem fone | **Hipótese provável** (seção 8) |

## 3. Correções

**F1.** O aviso é do programa: é retirado de qualquer texto do modelo e não volta a ele pelo histórico.

**F2.** Comparação conservadora, sem biblioteca nova. Ignora maiúsculas, pontuação de frase e o "eu" ou "o
usuário" inicial; aceita a palavra digitada sem acento; trata "gosto/gosta", "adoro/adora" e outros poucos
verbos, só quando abrem a frase. Continuam separados: negação, "avó/avô", "pais/país", "C++/C", "2,5/25" e
frases com palavras a mais ou a menos. **Registros já existentes não são apagados nem alterados.**

**F3.** O modelo recebe a instrução de escrever algarismos. Como garantia, em pedidos de conta o programa
converte o que vier por extenso, sem arredondar. Na conversa ao vivo, a transcrição da resposta de uma
conta também é convertida. A voz lê os algarismos por extenso.

**F4 e F5.** Em "lembre que…" sem nada novo gravado, quem responde é o programa, com uma só mensagem:

| Situação | Mensagem |
|---|---|
| Gravado | A resposta do modelo, ou "Anotado! Vou me lembrar disso." |
| Já existia | "Isso eu já sabia, pode deixar." |
| Recusado | "Isso eu não guardo na memória: parece um dado sensível." |
| Memória desligada | "Minha memória está desligada, então não guardei isso." |
| Falha de gravação | "Não consegui gravar isso na memória." |
| Nada foi feito | "(Não gravei nada novo na memória.)" |

Na voz, a função `lembrar` agora distingue "ok" de "já sabia", e a instrução pede que ele só diga que
anotou quando receber "ok".

**F6 e F7.** Só os testes mudaram: a biblioteca é carregada antes de cronometrar, e o teste da agenda
espera a primeira sincronização terminar. Nenhum limite de tempo foi aumentado.

### O que o programa não consegue verificar

- Frases livres do modelo fora de "lembre que…" (por exemplo "anotei" numa conversa comum).
- Tudo o que o modelo **fala** na conversa ao vivo: a instrução reduz o risco, sem garanti-lo.
- "Lembre que…" acompanhado de outro pedido em frases separadas: a resposta do modelo é mantida e o estado
  é acrescentado ao final, então as duas partes ainda podem se contradizer.
- "Lembre que X e me conte uma piada", numa frase só e sem gravação: a piada se perde.
- "Lembra que…?" é tratado como pergunta e a resposta do modelo é mantida.

## 4. Testes automatizados

- **640 aprovados**: 591 anteriores e 49 novos (`tests/test_correcoes_2a2.py`).
- Antes da correção, 31 dos 49 falhavam pelo comportamento (os outros 18 guardam contra junções erradas).
- 3 rodadas sem carga (24 a 25 s) e 3 com o processador a 100% (47 a 51 s): todas com 640.
- Os dois testes antes instáveis: 15 execuções sob carga, nenhuma falha.
- `flake8`: os mesmos 5 avisos antigos, em arquivos não tocados.

**Mudanças em testes existentes**, a declarar:

- `test_correcoes_2a1.py`: um caso exigia "Anotado! (Não gravei nada novo na memória.)", a contradição que
  o F4 proíbe. A expectativa passou a ser só o aviso.
- `test_robustez_vivo.py` e `test_agenda_janela.py`: correções do F6 e do F7.
- Nenhum teste foi removido.

A instrução do modelo ganhou uma frase (algarismos) num trecho que o teste de contrato não fixa.

## 5. Testes reais (provedores, sem janela)

Um pedido por vez, pasta temporária, nome fictício, **memória compartilhada** entre os provedores.

| Teste | Nvidia | Gemini |
|---|---|---|
| Café, 2 vezes cada, alternando | 20,3 s "Anotado!"; 6,7 s "já sabia" | 3,4 s e 1,2 s "já sabia" |
| Senha | Recusada, 9,2 s | Recusada, 5,3 s |
| Memória desligada | Correto, 17,4 s | Correto, 2,8 s |
| Conta (texto) | **4395,66**, 69,9 s | **4395,66**, 98,2 s |
| Voz, função `lembrar` (4 casos) | "ok", "já sabia" (2x), recusa | (não usa IA) |
| Voz, função `pensar` | 4395,66054…, 64,0 s | 4395,66054…, **151,7 s** |

A memória terminou com um registro de café e um de chá: **F2 confirmado ao alternar de provedor**.

**Gemini forte:** 503 numa chamada e sem resposta em outra. **Não homologado.** Na conta por texto, o forte
dos dois provedores falhou e o modelo rápido do Gemini respondeu.

**Risco novo medido:** 151,7 s passa do prazo de 130 s da voz. O teste chamou a função direto; na conversa
ao vivo, essa resposta teria sido dada como cancelada. Não foi corrigido: está fora do escopo e depende
dos modelos gratuitos.

## 5.1. Testes na janela do executável (29/12, 01h17 a 01h26)

Por automação de interface, um pedido por vez, dados de homologação.

| Teste | Preferido | Resultado | Tempo |
|---|---|---|---|
| Café, já gravado (3x) | Gemini | "Isso eu já sabia, pode deixar." uma vez por pedido | 3 a 7 s |
| Café, já gravado (2x) | Nvidia | Igual | 27 e 45 s |
| Fato novo (suco de caju) e variações dele | Gemini e Nvidia | Um só registro; depois "já sabia" | 2 a 27 s |
| Senha do wifi | Gemini e Nvidia | Recusada, nada gravado | 2 e 8 s |
| Memória desligada | Gemini | Aviso correto; arquivo inalterado | 5 s |
| Conta | Gemini (respondeu a Nvidia, após 503) | "4395,66054054054" | 55 s |
| Conta | Nvidia | "4395,66" | 22 s |
| Agenda: marcar, consultar, desmarcar | Gemini | Correto (30/12, o "amanhã" do dia do teste) | 2 s cada |
| Sem internet: conta e "lembre que" | Gemini | Falha explicada, tela livre, memória inalterada | 6 e 5 s |

O "sem internet" usou um proxy inexistente só no processo do Simão; a rede da máquina não foi desligada.
Para isso o Simão de homologação foi encerrado, aberto com o proxy e depois reaberto normalmente.

Observações:

- A voz natural do Gemini ficou indisponível durante os testes (429, cota).
- Às 01:14:38, antes da abertura do executável testado, o registro mostra `PortAudioError` na escuta do
  chamado. O arquivo `simao/voz/escuta.py` não mudou desde a Etapa 1. Causa não investigada.
- Configurações restauradas (Gemini preferido, memória ligada). Ficou na memória de homologação o registro
  de teste "gosta de suco de caju", que a automação não conseguiu apagar.
- Capturas e respostas: `build\etapa2a2\evidencias\ui\`.

## 7. Executável

`D:\DOC\Simao\build\etapa2a2\dist\Simao\Simao.exe`

- SHA-256: `e1d47ecaa7c12c4cb016fb6403fa1810346f7aba89f97e51fefb4aac3406e85d`
- Autoteste aprovado; contém o marcador `HOMOLOGACAO`; nenhum fonte mais novo que ele.
- Aviso de compilação: `tzdata` não encontrado. O projeto não usa essa biblioteca.
- Produção intacta: `89329df8…bc88dc`; dados de produção com os mesmos hashes.

## 8. Observação da conversa ao vivo (executável da 2A.1)

O proprietário mostrou que o Simão transcrevia a própria voz como se fosse dele e se interrompia. A opção
"Na conversa ao vivo, interromper falando (só com fone)" estava ligada, na homologação e na produção; com
ela, o microfone fica aberto enquanto ele fala e o programa não tem cancelamento de eco. O comportamento
é o mesmo da Etapa 1. **Não houve correção no código.** Falta confirmar que o eco some com a opção
desligada.

## 9. Pendências de homologação humana

1. Conversa ao vivo com a opção de interromper desligada (já está): eco, conta e "lembre que…".
2. Botão Falar e chamado "Simão".
3. Ouvir a leitura em voz alta dos algarismos.
4. Se quiser, repetir a conta com o cabo ou o Wi-Fi desligado.

Na memória de homologação estão os registros de teste "gosta de cafe" (de antes da correção) e "gosta de
suco de caju". Podem ser apagados em Configurações.

## 10. Riscos residuais

1. Os itens da seção 3 que não podem ser verificados.
2. A comparação de fatos não reconhece sinônimos nem outra ordem das palavras; repetições assim continuam.
3. Verbos fora da lista não são igualados.
4. A conversão de números só age em pedidos de conta; "um" sozinho fica por extenso, assim como "milhão e
   meio".
5. Raciocínio por voz com o Gemini preferido pode estourar os 130 s.
6. Sem internet, a mensagem não diz que o fato não foi guardado (já apontado na 2A.1).

Nada da 2B, 2C, 2D, do overlay ou do visual foi implementado.
