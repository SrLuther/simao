# Etapa 2E: anexos, resposta escrita e imagens (30/12/2026)

**Situação:** implementada e testada no que dá para testar sem o proprietário. **Não homologada.**

## Entrega

- `D:\DOC\Simao\build\etapa2e\dist\Simao\Simao.exe` (dados de homologação), autoteste aprovado.
- SHA-256: `d578cf31d19fdb2aa15250ad777dfe1a50867ea262349df22ba0309d26fd5665`
- Dependência nova: `pypdf` 7.4.2 (gratuita). Sem commit, produção ou versão nova.

## O que há

- **Anexar** PDF, Word, Excel, PowerPoint, texto, código ou imagem (`simao/anexos.py`). Limites: 20 MB e 40 mil
  caracteres. O arquivo vale para as próximas perguntas até ser tirado.
- **Resposta detalhada**, com código formatado e "Copiar código"; a voz só avisa.
- **Criar imagem** pela Cloudflare gratuita (`simao/imagens.py`), com "Salvar imagem".
- **BytePlus** como 10º motor, o último da fila, só com os dois modelos listados.
- O conteúdo do arquivo é tratado como informação: não executa ações, não grava memória e não fica no
  histórico (ficam o nome e a resposta).

## Testes

| Tipo | Resultado |
|---|---|
| Automatizados (IA, rede e Cloudflare simuladas) | 994 aprovados, três rodadas |
| flake8 | só os 4 avisos antigos |
| Real: pergunta sobre um Word de teste | total certo; ignorou a ordem escrita dentro do arquivo |
| Real: tempo | anexo 2,9 s; resposta detalhada 4,5 s |
| Janela desenhada em 1400 e 1000 px | cabe |
| Real: imagem na Cloudflare, BytePlus, PDF e Office de verdade | **não testado** |

## Achados

- Os modelos fortes gratuitos levaram 117 s (Gemini) e mais de 240 s (Nvidia) num pedido curto. Por isso a
  resposta escrita usa o modelo rápido. O "pensar" da conversa por voz continua no forte, com limite de 90 s.
- Uma rodada da suíte travou uma vez, sem uso de processador; não se repetiu em mais de dez rodadas e a causa
  não foi identificada.

## Limitações

- Sem `.doc`, `.xls`, `.ppt`; sem cabeçalhos do Word nem notas de slide; datas do Excel saem como número.
- PDF digitalizado não é lido; em PDF misto, as páginas digitalizadas são puladas sem aviso.
- Imagem gerada só pelo botão, não por voz. O pedido vai para a Cloudflare.
- BytePlus: cota que não consta como renovável; sem "Free Tokens Only" ligado no painel há cobrança.

## Para você testar

1. Anexar um PDF e uma planilha suas (sem dados sensíveis) e perguntar algo que você sabe conferir.
2. Anexar uma foto e perguntar o que há nela.
3. Marcar "Resposta detalhada", pedir um programa e usar "Copiar código".
4. Com a Cloudflare cadastrada, escrever o pedido e clicar em "Criar imagem".

## Correções após o teste do dono (01/01/2027)

Executável 2E aberto pelo dono; a criação de imagem pela Cloudflare funcionou de verdade. Dois defeitos apareceram na mesma sessão:

1. **Anexar não funcionava na configuração de fábrica.** "Ler arquivos" nasce em "Perguntar", e o botão exigia "Permitir". Agora só "Negar" bloqueia: a escolha do arquivo na janela do Windows é a resposta à pergunta.
2. **Resposta "[imagem gerada]" sem imagem.** A marca guardada no histórico era repetida pelo modelo de conversa. Os pedidos de imagem deixaram de entrar no histórico; em consequência, o Simão não lembra, na conversa, da imagem que acabou de criar.

Três testes falharam antes da correção e passam depois. Suíte: 995 aprovados (uma rodada). flake8: só os 4 avisos antigos.

Executável corrigido: `build\etapa2e1\dist\Simao\Simao.exe`, aprovado no autoteste. Ainda não conferido pelo dono.


## Aprovação

Em 01/01/2027 o proprietário respondeu "está aprovado" após testar. A aprovação não incluiu commit, versão nova, publicação nem troca do `dist\Simao`.
