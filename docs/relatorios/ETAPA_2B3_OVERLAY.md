# Etapa 2B.3: overlay para jogos

Data: 29/12/2026. Ramificação `fase-1`, sobre o commit `57f2ef8` (2A a 2B.3 continuam sem commit).
Começada por sua ordem, depois da 2B.2. A 2B.4 (tradução e voz) não foi iniciada.

## 1. Parecer

**Aprovada por você em 29/12/2026** (o teste dentro de jogo continua por fazer). Mostrar, selecionar, ler, copiar e passar cliques funcionam na
tela real do Windows. **Nada foi testado dentro de um jogo**, e não declaro compatibilidade com o ARK.

Menor do que o pedido:

- **Modo de economia:** só descarta a imagem logo após ler. Não reduz outro consumo.
- **Indicador de captura:** é a própria tela de seleção, com instrução. A captura em si é instantânea e o
  overlay some nesse instante para não sair na foto.
- **Atalhos de microfone e de ouvir a tradução:** ficam para a 2B.4, que é quem traz essas funções.

## 2. Como usar

| Atalho padrão | Ação |
|---|---|
| Ctrl+Alt+O | mostrar ou ocultar |
| Ctrl+Alt+R | selecionar uma região (arraste; Esc cancela) |
| Ctrl+Alt+T | cliques passam para o jogo (liga e desliga) |
| Ctrl+Alt+C | copiar o texto lido |
| Ctrl+Alt+X | cancelar |

Em **Configurações → Overlay para jogos**: opacidade, economia, troca dos atalhos (com aviso de conflito e de
atalho ocupado), idiomas instalados, explicação do pacote de leitura, botão que abre os idiomas do Windows e
dois links da Microsoft (a pedido seu).

## 3. Arquitetura, dependências e decisões

| Arquivo | Papel |
|---|---|
| `simao/ocr.py` (novo) | leitura pelo OCR do Windows |
| `simao/atalhos.py` (novo) | ajustes (`overlay.json`) e atalhos |
| `simao/ui/overlay.py` (novo) | janela, seleção, captura |
| `simao/ui/overlay_config.py` (novo) | tela de configuração |
| `simao/windows.py` | registro de vários atalhos globais |
| `configuracoes.py`, `janela.py`, `__main__.py`, `seguranca.py` | ligação e rótulo da permissão |
| `tests/test_ocr.py`, `tests/test_overlay.py`, `tests/dados/texto_ocr.png` (novos) | testes |

- **Sem dependência nova.** O OCR é chamado pelo PowerShell; a imagem vai pela entrada do processo, sem arquivo.
  Alternativa avaliada: pacotes `winrt`, mais rápidos, mas seriam dependências novas.
- **O texto lido não vai para a conversa nem para provedores.** Instrução escrita na tela não vira ação.
- **Permissão:** usa a de captura de tela já existente, agora rotulada "página do navegador e região marcada no
  overlay". Quem já permitia a captura da página passa a permitir a região (que só acontece quando você marca).
- **Copiar** é um gesto seu, como o Ctrl+C: não depende da permissão de área de transferência, que continua
  valendo para o Simão agir sozinho.
- Só mecanismos comuns do Windows: sem injeção, sem ler memória ou rede do jogo, sem enviar nada a ele.

Custo: R$ 0,00.

Fontes oficiais citadas na tela:
<https://support.microsoft.com/en-us/windows/hardware/input-devices/manage-the-language-and-keyboard-input-layout-settings-in-windows>
e <https://learn.microsoft.com/en-us/windows/powertoys/text-extractor>.

## 4. Privacidade

- Captura só o retângulo marcado; a seleção não fotografa a tela.
- A imagem fica na memória até ocultar, capturar outra ou, no modo economia, até ler. Nada em disco, nada enviado.
- Não há histórico do texto lido. `overlay.json` guarda só aparência, posição e atalhos.

## 5. Testes

### Automatizados (tela, teclado e, salvo um, OCR simulados)

800 passando em três rodadas (43 novos em relação à 2B.2 corrigida); `flake8` só com os 4 avisos antigos. Um
deles lê de verdade uma imagem com o OCR do Windows. Nenhum teste anterior foi alterado nesta subetapa.

### Tela real (cliques e arrasto enviados à janela; atalhos pelo teclado do sistema)

| Cenário | Resultado |
|---|---|
| Ao abrir o Simão | overlay oculto |
| Ctrl+Alt+O, R, T, C, X | funcionaram |
| Selecionar três botões do próprio Simão | texto lido igual ao da tela, em 1,3 s |
| Cliques passam | o clique atravessa o overlay; o atalho desfaz |
| Configurações | mostra "pt-BR" instalado, explicação, botão e links |

Medida única: memória do processo de 245 para 251 MB após uma leitura. Os dados de homologação foram
devolvidos e a produção não mudou.

### Não testado

- **ARK e qualquer jogo**, janela sem bordas sobre jogo, tela cheia exclusiva, anticheat.
- Arrastar e redimensionar com o mouse físico; modo compacto e opacidade na tela real.
- Mais de um monitor (há um só, 1920×1080) e escala diferente de 100%.
- Texto pequeno, colorido ou sobre cenário de jogo; outros idiomas.
- Atalho ocupado por outro programa (há teste simulado).
- CPU, GPU e impacto no FPS (previstos para a 2B.5).

## 6. Limitações e riscos

- **Regras do jogo:** não achei política oficial do BattlEye sobre overlays. Confira antes de usar em servidor.
- Só o pacote **pt-BR** está instalado aqui: inglês e línguas latinas saem com possíveis erros; russo, chinês e
  afins exigem o pacote.
- Em alguns teclados, AltGr equivale a Ctrl+Alt; troque o atalho se atrapalhar a digitação.
- Jogo executado como administrador pode engolir os atalhos.

## 7. Entrega

`D:\DOC\Simao\build\etapa2b3\dist\Simao\Simao.exe`

SHA-256: `9050a818755e2e522350a579d9093215b25ba095ee08288744a6ede67ce33c6f`

Fontes da 2B.2 em `build\etapa2b2\fontes\fontes_2b2.tar`. Evidências em `build\etapa2b3\evidencias`.

## 8. Roteiro de homologação

1. Ctrl+Alt+O mostra e oculta; arraste a janela, redimensione pelo canto, teste Compacto e a opacidade.
2. Ctrl+Alt+R, arraste sobre um texto em inglês e confira a leitura. Corrija à mão e copie.
3. Ctrl+Alt+T: clique "através" do overlay e desfaça com o mesmo atalho.
4. Com o ARK em **janela sem bordas**: repita 1 a 3 com o bate-papo do jogo.
5. Repita em tela cheia exclusiva e anote o que acontece.
6. Em Configurações → Overlay para jogos, troque um atalho e abra um dos links.
