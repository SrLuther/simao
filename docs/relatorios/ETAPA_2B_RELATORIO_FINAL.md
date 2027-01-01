# Etapa 2B: relatório final (integração e homologação)

Data: 30/12/2026. Ramificação `fase-1`, sobre o commit `57f2ef8`; 2A a 2B continuam sem commit, sem versão nova
e sem tocar na versão em uso.

## 1. Parecer

**Tecnicamente pronta para a sua homologação final; não aprovada.** Os testes automatizados passam e as partes que
dá para medir sem você foram medidas de verdade. **Falta só o que depende de você:** falar ao microfone, ouvir o
som e usar dentro do ARK (inclusive o efeito no FPS). Nenhuma compatibilidade com jogo ou anticheat é afirmada.

Por sua ordem de 30/12/2026, sigo para a 2C sem esperar esta aprovação; o teste completo fica para o final.

## 2. O que a 2B entrega

| Subetapa | Conteúdo | Relatório |
|---|---|---|
| 2B.1 | permissões, pastas autorizadas, histórico | [2B.1](ETAPA_2B1_SEGURANCA.md) |
| 2B.2 | tarefas e níveis de autonomia | [2B.2](ETAPA_2B2_AUTONOMIA.md) |
| 2B.3 | overlay: selecionar região e ler o texto | [2B.3](ETAPA_2B3_OVERLAY.md) |
| 2B.4 | tradução e resposta por voz | [2B.4](ETAPA_2B4_TRANSLATOR.md) |
| 2B.5 | integração, medidas e este relatório | |

Arquitetura, permissões, fluxos, decisões e fontes oficiais de cada parte estão nesses relatórios.
Dependências novas: nenhuma. Custo: R$ 0,00.

## 3. Mudanças da 2B.5

- **Modo economia** agora também poupa cota: além de descartar a imagem, só traduz quando você aperta o botão.
- **Proteção na tradução:** um texto lido contendo `</texto>` conseguia fechar a marca que o separa da instrução
  ao modelo. Agora a marca é neutralizada.
- **Teste intermitente** `test_acao_presa_tem_tempo_limite`: a causa era a margem (prazo de 0,1 s mais carência de
  1,0 s contra limite de 1,4 s). Passou a conferir o mesmo comportamento sem medir relógio: a ação continua presa
  quando a conversa já terminou. O `test_instancia` só falha com duas suítes ao mesmo tempo (mesma trava), o que
  não é o uso normal.

Carregamento sob demanda, operações em segundo plano, cancelamento, limites de tempo, liberação da imagem e
tratamento de falhas já vinham das subetapas anteriores.

## 4. Medidas reais

Máquina: Ryzen 5 2400G (8 threads), GTX 1650 SUPER, 24 GB, um monitor 1920×1080 a 96 DPI.
Scripts e saídas em `build/etapa2b/medidas/`.

| Medida | Resultado |
|---|---|
| RAM do Simão, overlay fechado / aberto | 245 / 247 MB (privada 433 / 434 MB) |
| CPU parado, fechado / aberto | 0,09% / 0,10% |
| GPU parado | 0,0% |
| OCR do Windows (imagem de teste, inglês) | 0,9 s (0,87 a 1,13) |
| Tradução para português (Gemini) | 1,5 s (1,1 a 1,9) |
| Tradução para inglês | 1,5 s (1,2 a 7,3; há picos) |
| Voz do Windows, até começar a falar | 0,04 s |
| Transcrição no computador (padrão), áudio de 4,4 s | **7,1 s**; a primeira, 11 s |
| Transcrição pelo Google (opção em Configurações) | 1,9 s (um pico de 8 s) |
| Cota | 1 pedido por tradução; 1 por transcrição, se for a do Google |

O áudio da transcrição foi gerado pela voz do Windows, não é a sua voz. Ela entendeu "Volte pode me ajudar..."
em vez de "Você pode me ajudar...": revise o texto antes de enviar.

**Recomendação:** para responder rápido no jogo, escolha a transcrição do Google. O custo é que o áudio da fala
passa a sair do computador; a escolha é sua e não a mudei.

**Não medido:** FPS com jogo aberto, latência da voz natural na internet, consumo durante uma sessão longa.

## 5. Testes

**845 passando em três rodadas seguidas** (840 antes da 2B.5; 5 novos, vistos falhando antes). Nenhum removido.
`flake8` só com os 4 avisos antigos.

### Segurança (spec §33), em testes automatizados

| Item | Onde |
|---|---|
| Acesso autorizado, negado, revogado | `test_seguranca.py`, `test_permissoes_tela.py` |
| Contornar pasta (junção, `..`) | `test_seguranca.py` |
| Risco alto e crítico | `test_seguranca.py`, `test_autonomia.py` |
| Instrução maliciosa no texto lido | `test_tradutor.py` (só é traduzido; o tradutor não tem ferramentas) |
| Instrução maliciosa em conteúdo recebido | `test_seguranca.py` |
| Credenciais | `test_ia.py`, `test_privacidade_do_log.py` |
| Módulos isolados (nada roda ao instalar) | `test_autonomia.py` |
| Cancelamento, recuperação, duplicidade, evidência | `test_autonomia.py`, `test_nucleo.py`, `test_robustez_vivo.py` |

### Funcionais (spec §34)

| Item | Como foi conferido |
|---|---|
| Captura, OCR, tradução nos dois sentidos, edição | tela e provedores reais na 2B.3/2B.4 |
| Instalação de pacote de idioma | real, por você |
| Falha de conexão, cota, troca de provedor | simulado |
| Vários monitores, outras resoluções | simulado (só há um monitor) |
| Conflito de atalhos | simulado |
| Transcrição | real com áudio gerado; **sua voz: falta** |
| Som da síntese | **falta** |
| ARK | **falta** (está instalado; não foi testado) |

As regras dos jogos e anticheats: não achei política oficial do BattlEye sobre overlays comuns. O Simão não
injeta nada, não lê memória, não toca na rede do jogo e não envia mensagens; isso não garante que o anticheat
aceite a janela.

## 6. Riscos residuais e limitações

- Tradução e transcrição podem errar; confira antes de enviar.
- Tela cheia exclusiva não permite captura: use janela sem bordas.
- A voz do Windows é em português; texto em outro idioma soa mal quando a voz natural está sem cota.
- A transcrição local é lenta neste computador.

## 7. Arquivos

Novos: `simao/nucleo/`, `numeros.py`, `ocr.py`, `atalhos.py`, `tradutor.py`, `ui/overlay.py`,
`ui/overlay_config.py`, `ui/permissoes.py`, `ui/tarefas.py` e seus testes.
Alterados: `__main__.py`, `agenda.py`, `cancelamento.py`, `conversa.py`, `ia.py`, `memoria.py`, `windows.py`,
`ui/janela.py`, `ui/configuracoes.py`, `voz/acoes.py`, `voz/escuta.py`, `voz/vivo.py`.

## 8. Entrega

`D:\DOC\Simao\build\etapa2b\dist\Simao\Simao.exe` (autoteste aprovado; usa os dados de homologação)

SHA-256: `276257c63e85d979fae127f5fc1ee7f3d0d03a3d28364d135efd1eecf182cd98`

## 9. Roteiro manual

1. Ctrl+Alt+O, Ctrl+Alt+R, marque uma mensagem em inglês; confira a tradução.
2. Ctrl+Alt+V: ouça.
3. Ctrl+Alt+M: responda falando; corrija uma palavra; confira a nova tradução; Ctrl+Alt+P e cole.
4. Ligue a economia em Configurações → Overlay: nada deve ser traduzido sem o botão.
5. No ARK em janela sem bordas, repita e compare o FPS com o overlay fechado e aberto.
6. Silencie o Simão e aperte Falar: deve recusar.
