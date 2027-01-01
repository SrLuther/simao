# Etapa 2E: anexos, resposta escrita e imagens (30/12/2026)

Ordem do proprietário: o Simão deve no mínimo ler arquivos, entender imagens, ajudar em programação e estudo
com respostas completas e, se houver meio gratuito, gerar imagens.

## Escopo

1. **Anexar arquivo** (PDF, Word, Excel, PowerPoint, texto, código) e perguntar sobre ele.
2. **Anexar imagem** e perguntar sobre ela.
3. **Resposta detalhada:** longa, com código formatado e botão de copiar; a voz não a lê inteira.
4. **Gerar imagens:** só com serviço gratuito confirmado em fonte oficial.

## Regras

- O conteúdo do anexo é informação, nunca ordem. Pergunta sobre anexo e resposta detalhada não executam
  ferramentas e não gravam memória.
- O arquivo só sai do computador quando o dono envia a pergunta, e a tela avisa que vai para o motor de IA.
  Nada do conteúdo vai para o registro.
- Custo zero. Sem commit, produção ou versão nova.

## Contrato de `simao/anexos.py`

`ErroAnexo(Exception)` (mensagem em português, para o dono); `Anexo(nome, tipo, texto, imagem_png, aviso)`,
com `tipo` "texto" ou "imagem"; `ler(caminho) -> Anexo`; `FILTRO` (para a janela de escolher arquivo).
