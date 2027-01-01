# Etapa 2D: experiência visual (30/12/2026)

**Situação:** implementada e testada no que dá para testar sem você. **Não homologada.**

Subetapas: [2D.1](ETAPA_2D1_IDENTIDADE.md) · [2D.2](ETAPA_2D2_PERSONAGEM.md) ·
[2D.3](ETAPA_2D3_INTERFACE.md) · [2D.4](ETAPA_2D4_SENSORIAL.md)

## Entrega

- Executável: `D:\DOC\Simao\build\etapa2d\dist\Simao\Simao.exe` (dados de homologação).
- SHA-256: `afbddd26f27c6779d4b6a58c12e351bce562f6cd10f5bcba6bd6f1b862764868`
- A imagem vai dentro do executável; ele não depende da sua pasta de imagens.
- Dependências novas: nenhuma. Licenças: imagem fornecida por você; desenho vetorial e sons próprios.
- Custo: R$ 0,00. O personagem roda no computador e não consulta IA.
- Sem commit, push, mudança de versão ou de produção (executável e dados com os mesmos hashes).

## Arquivos

Novos: `simao/visual/`, `simao/ui/{modos,aparencia,desempenho}.py`, `assets/pantera/`,
`tests/test_visual.py`, `tests/test_visual_janela.py`.
Alterados: `simao/ui/{janela,tema,configuracoes,overlay,permissoes,tarefas}.py`, `simao/{conversa,ia}.py`,
`simao/nucleo/tarefas.py`, `simao/voz/{natural,vivo}.py`, `simao/__main__.py`, `iniciar.py`.
Removidos: `simao/ui/aro.py`, `tests/test_aro.py`.

## Testes

| Tipo | Resultado |
|---|---|
| Automatizados (inclui simulados de áudio, rede e permissões) | 907 aprovados, três rodadas |
| flake8 em `simao` e `tests` | 4 avisos antigos, nenhum novo |
| Autoteste do executável, com a imagem incorporada | aprovado |
| Executável real: abrir, compacto, expandir, imersivo, sair | funcionou |
| Desenho real em 100% e 150% | conferido por imagem; botões cortados corrigidos |
| 10 minutos aberto e parado | sem crescimento de memória |
| Voz de verdade, sons no alto-falante, jogo, vários monitores | **não testado** |

## Desempenho

| Medida | 2C | 2D |
|---|---|---|
| Janela visível após abrir (s) | 2,94 / 2,62 / 2,66 | 5,28 (1ª vez) / 2,96 / 2,62 |
| Memória parado (MB) | 245 a 247 | 245 a 256 |
| Processador parado | abaixo de 0,1% | 0,04% a 0,08% |
| Placa de vídeo parado | 0% | 0% |
| 10 minutos parado | não medido | 252 → 241 MB, 0,041% |

Só o desenho em atividade (script em `build/etapa2d/medidas/atividade.py`, em % do processador inteiro, 8
núcleos lógicos):

| Perfil | Janela normal, ouvindo | Tela cheia, ouvindo | Quadros/s |
|---|---|---|---|
| Econômico | 0% | 0% | 0 |
| Equilibrado | 0,07% | 0,68% | 30 |
| Imersivo | 0,05% | 1,17% | 62 |

A medição de 10 minutos foi feita no executável anterior a duas correções pequenas (relógio da animação e
identificador na janela de tarefas). Os modos também foram abertos no executável anterior; o final passou no
autoteste e abriu a janela. Não foram medidos: processador e placa de vídeo do executável em uma
conversa real, tempo de resposta da interface e efeito sobre o FPS de jogos.

**Limites propostos, para você aprovar:** parado, até 1% de processador e 300 MB; abrir em até 4 s (fora a
primeira vez); animação em tela cheia, até 2% de processador.

## Evidências

Em `build/etapa2d/medidas/`: `estados.png`, `central.png`, `compacto.png`, `imersivo.png`, `aparencia.png`,
`overlay.png`, `ouvindo.png` e a pasta `150/`. A animação em si se vê em Central → Aparência e sons.

## Limitações e riscos

- No imersivo o rosto é ampliado cerca de 2,4 vezes e fica um pouco suave.
- Com a voz do Windows, os olhos não acompanham o volume da fala.
- Na primeira abertura o tema passa a ser "Pantera". Volta-se em Configurações.
- Falta aviso automático de que a aparência segue fiel à referência: isso é julgamento seu.

## Como reverter

Nada foi instalado nem publicado: basta continuar usando o executável de produção. Para desfazer no código, a
alteração está só na pasta de trabalho, sem commit; atenção que ela divide arquivos com as etapas 2A a 2C.

## Roteiro de homologação

1. Abrir o executável e olhar a pantera: parece a sua referência? A cruz e os circuitos estão certos?
2. Falar "Simão" e conversar: os olhos ficam ciano ouvindo, violeta pensando, azul falando?
3. Silenciar: olhos apagados e "Microfone desativado".
4. Compacto: arrastar, falar, expandir. Imersivo: sair com Esc.
5. Central → Aparência e sons: ouvir as amostras, mudar uma cor, ligar movimento reduzido e OLED.
6. Deixar 2 minutos parado no modo OLED e ver o escurecimento.
7. Abrir o overlay sobre o ARK e comparar o FPS com o Simão aberto e fechado.
8. Com um segundo monitor ou outra escala do Windows, repetir o passo 4.
9. Navegar pela janela só com Tab e Enter.

## Parecer

Pronta para o seu teste. A aparência, as cores, os sons e os limites de desempenho dependem da sua aprovação.
