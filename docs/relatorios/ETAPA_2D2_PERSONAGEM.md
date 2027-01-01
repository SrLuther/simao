# Etapa 2D.2: personagem e animações (30/12/2026)

- `simao/visual/estados.py`: fonte única dos 14 estados. Prioridade, do mais forte ao mais fraco: encerrando,
  autorização, falha, ouvindo, falando, executando, raciocinando, pensando, trocando de provedor, concluído,
  sem conexão, iniciando, microfone desativado, repouso. Estado que é fato é relido do programa; o que é
  evento vence sozinho. O aviso "Microfone aberto" é um texto à parte, que nenhum estado esconde.
- `simao/visual/pantera.py`: rosto fixo; só os olhos e, de leve, os circuitos mudam de cor. Transição suave,
  pulsação, piscada, movimento reduzido. O relógio para com a janela escondida.
- Voz: usa o nível de áudio que a escuta e a conversa ao vivo já calculam; nenhuma captura nova nem gravação.
  Com a voz do Windows (reserva) não há nível de áudio e o brilho fica fixo.
- `simao/visual/preferencias.py`: perfil, intensidade, velocidade, cores por estado, animações (visual.json).
- Correção achada na medição: o relógio do Windows entregava 21 quadros/s no lugar de 30 e a animação ficava
  lenta. Passou a ser preciso e a usar o tempo real.
- Testes: `tests/test_visual.py`.
