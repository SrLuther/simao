# Etapa 2D.3: interface (30/12/2026)

- Janela principal com a pantera, o estado em texto e o menu **Central**: motores de IA, permissões e
  ferramentas, memória, overlay e tradutor, aparência e sons, desempenho. Tarefas, agenda, histórico e
  configurações continuam onde estavam.
- **Compacto** (`simao/ui/modos.py`): janelinha arrastável, sempre à frente, com opacidade; volta para a tela
  se a posição guardada ficar fora dos monitores. **Imersivo**: tela cheia, preto, sai com Esc.
- Motores de IA e tarefas reaproveitam as telas da 2C e da 2B; não há um segundo gerenciador. A janela de
  tarefas passou a mostrar o identificador da tarefa.
- Acessibilidade: tamanho do texto, mais contraste, foco por teclado, estado sempre escrito além da cor. A
  escala geral da interface é a do Windows; não há controle próprio.
- **Removidos** `simao/ui/aro.py` e `tests/test_aro.py` (o aro foi substituído pela pantera). Testes ajustados
  aos novos estados: `test_chamado_e_aro.py`, `test_silencio_e_eco.py`, `test_permissoes_tela.py`.
- Testes: `tests/test_visual_janela.py`.
