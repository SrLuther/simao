# Etapa 2B.4: tradução e resposta por voz

Data: 29/12/2026. Ramificação `fase-1`, sobre o commit `57f2ef8` (2A a 2B.4 continuam sem commit).
Começada depois de você aprovar a 2B.3. A 2B.5 não foi iniciada.

## 1. Parecer

**Pronta para a sua homologação, não aprovada.** Leitura, tradução, resposta digitada e bloqueio de tradução
desatualizada funcionam na tela real, com os provedores reais. **Falar de verdade ao microfone, ouvir o som e
usar dentro de um jogo não foram testados.**

Menor do que o pedido:

- **Terminologia por jogo:** há um glossário único, editável, não um por jogo.
- **Histórico de traduções:** não existe. Nada é guardado, então não há o que desativar.
- **Seleção de provedor:** usa a preferência e a troca automática que o Simão já tinha.

## 2. Como funciona

1. Ctrl+Alt+R e arraste sobre a mensagem.
2. O original e a tradução em português aparecem. **Ouvir** (Ctrl+Alt+V) fala a tradução; há opção para falar
   sozinho.
3. **Falar** (Ctrl+Alt+M): diga a resposta em português; revise o texto.
4. A tradução para o idioma da mensagem aparece embaixo. **Copiar resposta** (Ctrl+Alt+P) e cole no jogo.

Se o idioma for identificado errado, escolha em "automático"; o de resposta, em "o idioma da mensagem".
O botão "Ler de novo" passou a se chamar **Reconhecer de novo** e avisa quando termina.

## 3. Arquitetura e decisões

| Arquivo | Papel |
|---|---|
| `simao/tradutor.py` (novo) | pedido de tradução aos provedores existentes |
| `simao/ui/overlay.py`, `overlay_config.py` | quatro áreas, opções, glossário |
| `simao/voz/escuta.py` | ditado: o texto vai só para quem pediu |
| `simao/atalhos.py`, `__main__.py` | três atalhos novos e ligação |
| `tests/test_tradutor.py` (novo) | testes |

- Sem gerenciador de IA novo e sem dependência nova. Custo: R$ 0,00 (consome a cota gratuita).
- O que você dita no overlay **não** vira pedido na conversa.
- O texto lido é tratado como dado: o pedido diz que nunca é uma ordem, e a resposta só é exibida.
- Editar um texto apaga a tradução dele na hora; resultado atrasado é descartado.
- Não grava com o Simão silenciado nem durante a conversa ao vivo.

## 4. Privacidade

- A imagem da tela não sai do computador.
- **Saem:** o texto lido e a sua resposta (Gemini ou Nvidia); o texto falado pela voz natural (Google); e o
  áudio da sua fala, se a transcrição em Configurações for a do Google.
- Traduzir exige a permissão de internet; falar, a de microfone. Dá para desligar a tradução automática.
- Nenhum histórico; `overlay.json` guarda aparência, atalhos, opções e o seu glossário.

## 5. Testes

### Automatizados (modelo, voz, microfone e tela simulados)

825 passando. 25 novos em `test_tradutor.py`. `flake8` só com os 4 avisos antigos. O `flake8` achou um erro
que os testes não viam (o módulo `tradutor` era escondido por uma variável do `__main__`); corrigido, com teste
para que uma falha inesperada não deixe a tela parada.

**Teste intermitente:** uma rodada feita enquanto o Simão abria teve 1 falha em 825; a saída se perdeu. Cinco
rodadas seguidas passaram. Sob carga (três suítes ao mesmo tempo), `test_acao_presa_tem_tempo_limite`
(Etapa 1, não alterado aqui) falha por medir 1,41 s contra um limite de 1,4 s; é o provável responsável, sem
prova. `test_instancia` também falha assim, mas porque as suítes paralelas disputam a mesma trava.

### Tela real, provedores reais

| Cenário | Resultado |
|---|---|
| Ler texto em inglês e traduzir | traduzido em 3,4 s, coordenadas preservadas |
| Resposta escrita em português | em inglês em 2,3 s |
| Editar a resposta | envio esvaziado e Copiar desligado na hora; nova tradução em 1,8 s |
| Falar e apertar de novo | abriu "Ouvindo" e fechou |
| `overlay.json` | não guarda o que foi lido |

Essa rodada foi no executável anterior à última correção (o aviso do microfone ficava na tela depois de
cancelar); o final passou no autoteste. Dados de homologação devolvidos; produção inalterada.

### Não testado

- Falar de verdade: captura, transcrição e sua revisão.
- Ouvir: acionei o botão, mas não tenho como escutar o som.
- Idiomas além do inglês; glossário com o modelo real; gírias de jogo.
- ARK e qualquer jogo; cota esgotada e sem internet na tela real (há testes simulados).
- Os três atalhos novos pelo teclado.

## 6. Limitações e riscos

- A tradução automática pode errar gíria e abreviação: confira antes de enviar.
- Um texto lido com instruções maliciosas pode, no máximo, produzir uma tradução errada.
- Mensagens até 2000 caracteres.
- A voz natural tem cota; acabando, fala a voz do Windows, em português, o que soa mal para texto em inglês.

## 7. Entrega

`D:\DOC\Simao\build\etapa2b4\dist\Simao\Simao.exe`

SHA-256: `6544f41f0e25fa501136786879ea0acf6c0624dcfb43f4f453dd2a9debf6dd61`

## 7.1 Acréscimo pedido depois: instalar o pacote de leitura por um botão

Em **Configurações → Overlay para jogos**: escolha o idioma (12 opções) e **Instalar pacote de leitura**. O
Windows pede a confirmação de administrador; o Simão executa `Add-WindowsCapability` só para o pacote
`Language.OCR` daquele idioma, baixado pelo Windows Update. O caminho manual e os links continuam.
Recusa, idioma sem pacote e falha têm frase própria; só diz "instalado" se o idioma aparecer na lista.

- Testes: 12 novos, vistos falhando antes; **837 passando** em três rodadas. Os dois scripts foram analisados
  pelo PowerShell e o código de saída conferido sem elevação.
- **Não testado:** a instalação real, a janela de confirmação do Windows e a tela nova no executável.
- Executável: `D:\DOC\Simao\build\etapa2b4b\dist\Simao\Simao.exe`, SHA-256 `7df2cef2fc4c0d384cc57bcb415032ccf1c9873d4886d45511342039b169e165`.

**Instalação real (30/12/2026):** você usou o botão para o inglês; o Windows passou a listar `en-US` e o OCR
leu a imagem de teste com ele. Levou até uns 15 minutos. Isso substitui o "não testado" acima para a instalação.

**Lista de idiomas** (pedido seu): cada idioma aparece como instalado ou não. 838 testes passando. Executável:
`D:\DOC\Simao\build\etapa2b4c\dist\Simao\Simao.exe`, SHA-256 `8fec1e6759da27bf184645369bc1d4663301db1c078c2a86f1c8981954230b81`.

**Botões de limpar** (pedido seu, 30/12/2026): **Limpar** esvazia a resposta e a tradução dela; **Limpar tudo**
zera o overlay. 840 testes. Executável: `D:\DOC\Simao\build\etapa2b4d\dist\Simao\Simao.exe`, SHA-256
`580a838cb47533e467de8da15efa76b811dccfb7f94f8a96dcfcf3c11744b5cf`. Não visto na tela real por mim.

## 8. Roteiro de homologação

1. Leia uma mensagem em inglês e confira a tradução; aperte Ouvir.
2. Aperte Falar, diga a resposta, corrija uma palavra e confira a nova tradução.
3. Copie a resposta e cole num bloco de notas.
4. No ARK em janela sem bordas, repita com o bate-papo.
5. Silencie o Simão e aperte Falar: deve recusar.
