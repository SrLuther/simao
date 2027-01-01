# Etapa 2C: vários motores de IA

Data: 30/12/2026. Ramificação `fase-1`, sobre o commit `57f2ef8`, sem commit, sem versão nova, sem tocar na versão em
uso. Feita pela sua ordem de 30/12/2026 de seguir até a 2D testando cada etapa.

## 1. Parecer

**Pronta para a sua homologação, com uma ressalva grande:** dos 9 provedores operáveis, **só Gemini e Nvidia foram
usados de verdade**, porque só há chaves deles. Os outros 7 foram conferidos pela documentação e testados com rede
simulada; cada um só pode ser dado como funcionando depois que você criar a chave e apertar **Testar**.

A especificação previa 17. Ficaram 9, porque 8 não atendem ao custo zero ou ao uso pessoal.

## 2. Provedores (fontes oficiais lidas em 30/12/2026)

| Provedor | Uso gratuito publicado | Fonte | Ressalva |
|---|---|---|---|
| Gemini | por minuto e por dia | ai.google.dev/gemini-api/docs/rate-limits | pode usar o que recebe |
| Nvidia | avaliação, por minuto | build.nvidia.com | plano de avaliação |
| Groq | ~10/min e 100/dia por modelo | console.groq.com/docs/rate-limits | a tabela do plano grátis é ambígua |
| OpenRouter | 50/dia, só `:free` | openrouter.ai/docs/api-reference/limits | provedores podem registrar |
| Cloudflare | 10.000 neurons/dia, para no limite | developers.cloudflare.com/workers-ai/platform/pricing | precisa do ID da conta |
| Requesty | 200/dia, funciona com saldo zero | docs.requesty.ai/features/free-models.md | provedores podem treinar |
| Cohere | 1.000/mês | docs.cohere.com/docs/rate-limits | não vale para uso comercial |
| SEA-LION | 10/min | docs.sea-lion.ai/guides/inferencing/api.md | chave de teste |
| Token Harbor | franquia a cada 7 dias | tokenharbor.ai/faq | guarda conversas até 24 meses |

### Fora (não contam como integração)

| Provedor | Motivo |
|---|---|
| AIHubMix | cota renovável só depois de depositar US$ 1 |
| Routeway | os termos pedem forma de pagamento |
| Kilo Gateway | não publica tamanho nem período da cota |
| LLM.Kiwi | sem limites e sem empresa identificada |
| OpenTyphoon | treina com o que recebe e proíbe dados pessoais |
| Pollinations | cache público das respostas anônimas e sem garantia |
| Puter | a API compatível é paga; o resto é JavaScript |
| OVHcloud | o teste real devolveu `x-ratelimit-limit-year: 1` sem chave: 1 pedido por modelo por ano, contra 2/min na documentação |

Alternativas a avaliar, **que não verifiquei**: Mistral, Cerebras e GitHub Models. Só entram se você aprovar a pesquisa.

## 3. Arquitetura

| Arquivo | Papel |
|---|---|
| `simao/ia.py` | continua a única porta de IA: ordem, troca, avisos, bloqueio de modelo pago |
| `simao/motores/catalogo.py` | uma linha por provedor; provedor novo é uma linha |
| `simao/motores/estado.py` | chaves cifradas, escolhas, cota, falhas, métricas, histórico (`motores.json`) |
| `simao/ui/motores.py` | painel, em Configurações → Motores de IA |

Todos usam o mesmo formato de chamada (compatível com o da OpenAI), então não há um adaptador por provedor:
o que muda é endereço, modelos e regra de gratuidade.

- **Modos:** preferencial (padrão, igual ao comportamento de antes), automático e manual (não troca sozinho; oferece
  alternativas).
- **Por função:** conversa, raciocínio, imagem e tradução podem começar por provedores diferentes.
- **Cota esgotada (429):** não insiste até renovar; espera de 1 min, dobrando até 1 h, ou o prazo que o provedor
  informar. **Outras falhas:** o provedor vai para o fim da fila por 30 s, dobrando até 15 min.
- **Avisos:** uma vez na troca e uma na volta, no chat e em voz, com motivo, previsão quando informada e
  "Custo adicional: R$ 0,00".
- **Cota restante:** só a informada pelo provedor; senão "Não informada". "Pedidos hoje" é contagem local.
- **Custo:** OpenRouter e Token Harbor só `:free`; Requesty só os 4 modelos gratuitos; Cloudflare sem os modelos
  pagos. Nos demais a gratuidade depende da conta: **não ligue pagamento nelas** (o painel avisa).
- **Memória e ferramentas:** continuam no Simão. A troca reenvia o mesmo contexto e não repete ação, porque o
  provedor só devolve texto.

## 4. Credenciais e privacidade

- Chaves novas cifradas pelo Windows (DPAPI), conferido de verdade; mascaradas na tela; só HTTPS; fora do registro.
- **Pendência:** as chaves de Gemini e Nvidia continuam em texto no `config.json`, como na versão 0.6.0. Cifrá-las
  faria a versão antiga deixar de lê-las; decida antes de eu mudar.
- Quem usar um provedor novo manda a ele a conversa recente e a memória relevante, como já acontecia com os dois.

## 5. Testes

**876 passando em três rodadas** (845 antes; 31 novos em `test_motores.py`, rede, relógio e cofre simulados).
`flake8` só com os 4 avisos antigos.

### Reais (`build/etapa2c/medidas/`)

| Cenário | Resultado |
|---|---|
| Nvidia, conversa / raciocínio | 1,8 s / 1,9 s |
| Gemini, conversa / raciocínio | 5,1 s / **42 s** |
| Modelo inexistente no Gemini | trocou para a Nvidia em 3,1 s e avisou |
| Modelo corrigido | voltou ao Gemini e avisou |
| OVHcloud anônimo | 1 resposta por modelo e bloqueio de um ano (recusado) |
| Painel | desenhado com fontes reais; a tabela saía espremida e foi corrigida |

### Recursos

RAM 245 a 247 MB, CPU abaixo de 0,1%, GPU 0%, pasta do programa 864 MB: iguais aos da 2B. Só há conexão quando
há pedido.

### Não testado

Os 7 provedores novos com chave; esgotamento e renovação reais de cota; ouvir o aviso falado; conversa por voz usando
os motores novos.

## 6. Limitações

- A conversa ao vivo, a voz natural e a transcrição pelo Google continuam só no Gemini.
- Não há troca para reconhecimento ou síntese de voz de outros provedores, nem chamada de ferramentas nativa.
- O automático mede tempo e falhas, não qualidade; não há avaliação sua das respostas.
- Os nomes de modelos e as cotas mudam: confira no painel e na fonte.
- O Groq não tem modelo de imagem configurado (não confirmado na documentação).

## 7. Entrega

`D:\DOC\Simao\build\etapa2c\dist\Simao\Simao.exe` (autoteste aprovado; dados de homologação)

SHA-256: `de9688a254463930f0636f1dc1369a8ae05b1047131409c9f81107f16b76315a`

Arquivos: novos `simao/motores/`, `ui/motores.py`, `tests/test_motores.py`; alterados `ia.py`, `chaves.py`,
`tradutor.py`, `ui/configuracoes.py`, `ui/janela.py`, `__main__.py`.

## 8. Roteiro manual

1. Configurações → Motores de IA: confira a tabela.
2. Para cada provedor que quiser: crie a chave no site (sem cadastrar cartão), cole, **Guardar**, **Testar**.
3. Modo manual em um deles e faça uma pergunta; volte para preferencial.
4. Para ver a troca: escreva um modelo inexistente no seu favorito, pergunte algo, ouça o aviso e apague o nome.
