# Núcleo central de ferramentas

Código em `simao/nucleo/`. Tudo o que o Simão sabe **fazer** a pedido da IA está registrado aqui, uma vez
só, e serve à conversa por texto e à conversa por voz.

(A pasta `ferramentas/`, na raiz, é outra coisa: scripts de quem desenvolve.)

## 1. Arquitetura

```mermaid
flowchart LR
    T["Conversa por texto<br/>(Nvidia ou Gemini)"] --> C
    V["Conversa ao vivo<br/>(Gemini Live)"] --> C
    C["Catalogo<br/>registro e execução"]
    C --> B["basicas/<br/>15 ferramentas"]
    B --> S["Serviços do Simão<br/>fontes, IA, navegador, agenda,<br/>memória, pasta, acesso remoto"]
    A["adaptadores.py"] -. "declarações e instrução" .-> T
    A -.-> V
    C -. "lê" .- A
```

| Arquivo | Papel |
|---|---|
| `contrato.py` | `Ferramenta`, `Parametro`, `Contexto`, `Resultado`, `Risco`. Não conhece provedor |
| `catalogo.py` | `Catalogo`: registrar, remover, consultar, validar e executar |
| `adaptadores.py` | Traduz o registro para o formato de cada provedor |
| `basicas/` | As ferramentas que o Simão já tinha, por assunto |
| `__init__.py` | `catalogo_padrao()` e `PADRAO`, o catálogo usado pelo aplicativo |

A lógica de cada assunto continua onde estava (`agenda.py`, `remoto.py`, `fontes.py`...). A ferramenta
só a apresenta ao núcleo.

## 2. Contrato de uma ferramenta

`executar(contexto, args) -> Resultado`. Os `args` chegam conferidos e só com os parâmetros declarados.

### Identificação e parâmetros
| Campo | Significado |
|---|---|
| `nome` | Identificador único: minúsculas, números e `_`, até 64 |
| `descricao`, `categoria` | Obrigatórios |
| `parametros` | `Parametro(nome, descricao, tipo, obrigatorio, maximo)`. Tipos: `texto`, `inteiro`, `numero`, `booleano` |
| `canais` | `texto`, `voz` ou os dois |

### Segurança e controle
| Campo | Significado | Quem usa hoje |
|---|---|---|
| `risco` | R0, `BAIXO` (R1), `MEDIO` (R2), `ALTO` (R3), R4 | a política: R3 confirma, R4 bloqueia |
| `alvo`, `alvo_param`, `impacto`, `riscos` | A pasta em que mexe e o que mostrar na pergunta | a política (2B.1) |
| `interna`, `verificar` | Só muda dado do Simão; como conferir que o efeito aconteceu | níveis e tarefas (2B.2) |
| `permissoes` | As 14 de `seguranca.CENTRAIS`, ou as próprias do Simão | a política (2B.1) |
| `requisitos` | Ex.: `agenda`, `internet` | só `agenda` é cobrado; os outros informam |
| `confirmacao` | A ação pede confirmação antes do efeito | informa; quem confirma é `remoto.py` e `agenda.py` |
| `altera` | Tem efeito: não roda duas ao mesmo tempo nem se repete | conversa ao vivo |
| `bloqueia_apos_internet` | Não roda depois de ler a internet, até a pessoa falar. Segue `altera` | conversa ao vivo |
| `prazo_s` | Limite de tempo; vazio é 30 s | conversa ao vivo |
| `cancelamento` | `antes_do_efeito`, `descarta_resultado`, `nao` | informa; o cancelamento está em `cancelamento.py` |
| `protegida` | Não pode ser removida | catálogo |

### Como o texto pede a ferramenta
A conversa por texto não usa "function calling": o modelo responde um JSON com `acao` e `termo`.

| Campo | Significado |
|---|---|
| `acao_texto`, `instrucao_texto`, `ordem_texto` | Nome da ação, linha na instrução e posição |
| `termo_texto` | Parâmetro que recebe o `termo`; os demais vêm do JSON pelo próprio nome |
| `pedido_texto` | `se_vazio` ou `sempre`: usar o que a pessoa escreveu |
| `exige_termo`, `exige_no_pedido`, `recusa_sem_pedido` | Condições para rodar |
| `recado` | Aviso antes de começar |
| `resumir`, `reserva` | O resultado passa pelo modelo; ferramenta reserva se não vier nada |

### Resposta padronizada
`Resultado(texto, ok, codigo, itens, de_fora, imagem, provedor, erro)`.

| `codigo` | Quando |
|---|---|
| `inexistente` | Não existe, não vale neste canal ou falta o serviço |
| `parametros` | Tipo errado, texto grande demais ou obrigatório ausente |
| `negada` | A política de autorização recusou |
| `fonte`, `ia` | Falha conhecida; o texto já é a mensagem para a pessoa |
| `falha` | Erro inesperado; a mensagem é genérica e o erro fica em `erro` |
| `ja_sabia` (com `ok`) | `lembrar`: o fato já estava guardado |
| `desligada`, `recusada`, `gravacao` | `lembrar`: não gravou; o texto diz por quê |

A resposta ao usuário segue o `Resultado`, não a frase do modelo.

`de_fora=True` é obrigatório quando o texto vem da internet ou de terceiros: é o que protege contra
ordens escondidas em páginas.

## 3. Fluxo de registro

```mermaid
flowchart TD
    I["import simao.nucleo"] --> P["catalogo_padrao()"]
    P --> R["registrar(ferramenta)"]
    R --> Q{"contrato válido?<br/>nome e ação de texto únicos?"}
    Q -- não --> E["ErroRegistro"]
    Q -- sim --> OK["disponível no texto e na voz"]
```

`remover(nome)` só vale para ferramentas não protegidas. Nada é procurado em disco, instalado nem baixado.

## 4. Fluxo de execução

```mermaid
sequenceDiagram
    participant M as Modelo de IA
    participant A as Conversa (texto ou voz)
    participant C as Catalogo
    participant F as Ferramenta
    M->>A: pede a ação
    A->>A: regras do canal (internet lida, "remoto" no pedido)
    A->>C: executar(nome, args, contexto)
    C->>C: existe? parâmetros? cancelada? autorizada?
    C->>F: executar(contexto, args)
    F-->>C: Resultado
    C-->>A: Resultado (e um Evento para os observadores)
    A-->>M: texto ou resumo
```

Na voz, `voz/acoes.py` continua cuidando de prazo, cancelamento, repetição e resposta atrasada, por fora
desse fluxo.

## 5. Interfaces disponíveis

| Interface | Para quê |
|---|---|
| `registrar`, `remover` | Entrada e saída de ferramentas |
| `obter`, `listar(canal, categoria)`, `nomes`, `por_acao_texto` | Consulta |
| `disponivel(f, contexto)` | Vale neste canal e com estes serviços? |
| `validar(f, args)` | Confere os parâmetros |
| `executar(nome, args, contexto)` | Sempre devolve `Resultado`; só o cancelamento atravessa |
| `autorizar` | Regra extra por cima da política; se quebrar, nega |
| `contexto.servicos.seguranca` | A política (`seguranca.py`). Sem ela vale o padrão, sem poder perguntar |
| `observar(funcao)` | Recebe `Evento(ferramenta, canal, ok, codigo, risco)`, sem parâmetros nem resultado |

## 6. Como adicionar uma ferramenta

1. Analise a segurança do código e obtenha a autorização do proprietário. **Uma ferramenta roda dentro
   do Simão, com acesso a tudo o que ele acessa**; os metadados são declarados por ela mesma e não a
   confinam.
2. Escreva os testes.
3. Crie um módulo em `simao/nucleo/basicas/`:

```python
from ..contrato import Ferramenta, Parametro, Resultado


def _dobro(ctx, args):
    return Resultado(args["valor"] * 2)


DOBRO = Ferramenta(
    "dobro", "Repetir um texto", "exemplo", _dobro,
    parametros=(Parametro("valor", "o texto", obrigatorio=True),),
    protegida=True,
    acao_texto="dobro", termo_texto="valor", ordem_texto=130,
    instrucao_texto='- "dobro": o usuário pede para repetir algo; "termo" é o texto.')
```

4. Inclua-a em `BASICAS` (`basicas/__init__.py`). Nada muda em `conversa.py` nem em `vivo.py`.
5. Se tiver efeito, marque `altera=True` e declare `permissoes`. Se ler de fora, devolva `de_fora=True`.
   Antes de qualquer efeito demorado, chame `cancelamento.conferir()`.
6. `tests/test_contrato.py` vai acusar a mudança no contrato. Atualize `tests/dados/contrato_etapa1.json`
   de propósito, conferindo a diferença.

## 7. Como integrar um provedor no futuro

1. Escreva em `adaptadores.py` uma função que percorra `catalogo.listar(canal=...)` e monte o formato dele.
   Já existem `gemini_ao_vivo` e `esquema_openai`.
2. Para cada chamada do modelo, chame `catalogo.executar(nome, args, Contexto(conversa, canal))`.
3. Aplique as regras do canal: bloqueio depois de ler a internet e, na voz, os prazos de `voz/acoes.py`.

`esquema_openai` ainda **não é usado**: a Nvidia e o Gemini por texto continuam recebendo a instrução
escrita, como antes.
