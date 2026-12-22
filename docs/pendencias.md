# Simão: pendências da fase 1 (22/12/2026)

Código na ramificação `fase-1` do repositório local.

## Ainda falta testar com você
- Voz pelo botão e por Ctrl+Alt+S, interrupção da fala e chamado "Simão" (acertos e disparos falsos).
- A lista "Pronto quando" do desenho, direto no .exe.

## Decisões que o Claude tomou sozinho (e o que acontece se estiverem erradas)
- Visual claro/escuro, gato gerado no Canva e atalhos acima do campo: só a aparência muda.
- Modelos: Nemotron 3 Nano Omni (conversa), Nemotron 3.5 Super VL (imagens), Nemotron 3 Ultra (perguntas pesadas); Gemini Flash Lite e Flash de reserva. Se a Nvidia tirar um deles do ar, é preciso trocar o nome.
- Escolha da voz (Maria ou Daniel) nas configurações.

## Melhorias menores apontadas pela revisão, deixadas para depois
- Filtro de dados sigilosos não pega frases como "o código do cofre é..." e recusa datas e "agência de publicidade".
- Arquivo de configuração com formato errado (mas JSON válido) é descartado sem cópia de segurança.
- Chave do Gemini inválida pode aparecer como "erro 400" em vez de "chave recusada".
- No navegador, "Voltar" não funciona após link que abriria nova aba; sites podem pedir para abrir outros programas.
- Previsão do tempo só tenta de novo depois de uma hora se a internet falhar; "amanhã" é respondido com a de hoje.
- O aviso de microfone aberto divide espaço com "Pensando...".
- Erro no microfone desliga o chamado sem atualizar as configurações.
- Nada impede abrir duas cópias do Simão.
- Alterar o nome por voz com as configurações abertas pode ser desfeito ao salvar.
- Uma falha num resumo da Wikipédia descarta os outros resultados.
