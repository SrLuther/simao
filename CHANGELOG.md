# Mudanças do Simão

Numeração `MAIOR.MENOR.CORREÇÃO`: o número do meio sobe quando entra função nova; o último, quando é só
conserto. Enquanto a primeira fase não for conferida por inteiro, o primeiro número fica em 0; a 1.0.0 é
a primeira versão aprovada. As versões 0.1.0 a 0.3.0 foram numeradas depois, a partir do histórico.

## [0.6.0] - 22/12/2026
### Novo
- A agenda aparece ao lado da conversa, com os botões Navegador e Agenda para alternar.

### Corrigido
- A agenda perguntava o dia e a hora sem parar, mesmo depois de informados.
- O que era marcado na agenda também ia parar na memória sobre o usuário.

## [0.5.0] - 22/12/2026
### Novo
- Agenda: marcar, consultar e desmarcar por texto ou voz, com aviso na hora, e o botão Agenda.
- Ligação opcional com o Google Agenda (passo a passo em `docs/google-agenda.md`).
- Acesso remoto pelo TailRemote: instalar em Configurações; ligar (sempre com confirmação na tela), desligar e
  consultar por texto ou voz, só pelo Tailscale.

A ligação com o Google e o TailRemote ainda não foram testados de verdade, só com respostas simuladas.

## [0.4.0] - 22/12/2026
### Novo
- Previsão do tempo de amanhã e dos próximos dias.
- Número da versão em Configurações e este registro de mudanças.
- Documentação completa do projeto em `docs/PROJETO.md`.

### Corrigido
- "Pensando..." sem fim, sem voz e sem atender ao chamado, quando a cota da voz natural acabava.
- Pergunta sobre amanhã respondida com o tempo de hoje.

### Interno
- Ajustes de estilo na janela e verificador de ortografia em português.

## [0.3.0] - 22/12/2026
### Novo
- Conversa ao vivo por voz e voz natural.
- Aro colorido e animado em volta do gato, com o estado escrito.
- Botão de silenciar.
- Lista de palavras que ele deve acertar e opção de transcrever pelo Google.

### Corrigido
- Chamado "Simão" que não respondia.
- O Simão ouvia a própria voz e se interrompia.

## [0.2.0] - 22/12/2026
### Novo
- Modelo mais forte para perguntas difíceis.
- Abrir pastas, com o gerenciador de arquivos RustyFiles.

## [0.1.0] - 22/12/2026
Primeira versão.

### Novo
- Conversa em português com Nvidia e Gemini, com troca automática.
- Notícias, Wikipédia, previsão do tempo de hoje e navegador integrado.
- Voz pelo botão e pelo chamado "Simão".
- Memória, saudações, temas claro e escuro, atalho e início com o Windows.
