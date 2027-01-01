# Etapa 2A (Núcleo central de ferramentas): relatório

> **Homologada pelo proprietário em 29/12/2026.** A declaração foi geral ("todas as anteriores estão
> homologadas"). O texto abaixo é o registro da época e mantém o que então não tinha sido testado.

27/12/2026 · base: commit `57f2ef8`, ramificação `fase-1` · sem commit, sem push, sem versão nova

## 1. Resumo executivo

O registro central está pronto e as 15 ferramentas existentes passam por ele, no texto e na voz. A
instrução do texto e as declarações da voz saem do registro **idênticas** às da Etapa 1.

Os 536 testes passam. **Falta a conversa real com a IA depois da mudança** (seção 9): os testes usam
modelos simulados, e por isso a etapa ainda não deve ser aprovada.

A versão em produção não foi tocada.

## 2. Diagnóstico inicial

| O quê | Onde estava |
|---|---|
| Declarações para a voz | `voz/vivo.py` |
| Descrição das mesmas ações para o texto | dentro da instrução, em `conversa.py` |
| Execução | duas cadeias de `if`, uma em cada arquivo |
| O que altera algo | `voz/acoes.py` e `voz/vivo.py` |
| Prazos | `voz/vivo.py` |

Os dois lados diferem de propósito em alguns pontos, preservados pelo campo `canal`:
- no texto, "pensar" cai no modelo rápido se o forte falhar; na voz, devolve o erro;
- no texto, notícias, Wikipédia, Google e leitura de página passam por um resumo do modelo;
- na voz, página vazia responde "A página está vazia.";
- "definir nome" só existe no texto; "lembrar" é função na voz e um campo do JSON no texto.

## 3. Arquitetura implementada

Descrita, com diagramas, em [nucleo-de-ferramentas.md](../nucleo-de-ferramentas.md). Em resumo:
`Ferramenta` (contrato com metadados), `Catalogo` (registro, validação, execução, resposta padronizada,
`autorizar` e `observar`) e adaptadores por provedor. Sem dependência nova.

## 4. Arquivos

| Situação | Arquivos |
|---|---|
| Novos | `simao/nucleo/{__init__,contrato,catalogo,adaptadores}.py`; `simao/nucleo/basicas/{__init__,consultas,navegador,computador,pessoal,agenda}.py` |
| Novos (testes) | `tests/test_nucleo.py`, `tests/test_contrato.py`, `tests/dados/contrato_etapa1.json` |
| Alterados | `simao/conversa.py`, `simao/voz/vivo.py`, `simao/voz/acoes.py` (86 linhas a mais, 177 a menos) |
| Documentação | `docs/nucleo-de-ferramentas.md`, este relatório, `CHANGELOG.md`, `docs/PROJETO.md` |

Nenhum teste anterior foi alterado.

## 5. Testes

| Grupo | Quantidade | Quando foram escritos |
|---|---|---|
| Anteriores (Etapa 1) | 462 | sem alteração |
| Contrato e comportamento (`test_contrato.py`) | 31 | 30 antes da mudança, passando no código antigo; 1 depois |
| Núcleo (`test_nucleo.py`) | 43 | antes do código, falhando por não existir o módulo |
| **Total** | **536** | |

Cobrem registro, identificadores repetidos ou inválidos, contrato incompleto, parâmetros, ferramenta
inexistente, remoção, falhas, cancelamento, autorização, auditoria sem conteúdo, registro simultâneo, os
dois formatos de provedor e uma ferramenta nova valendo no texto e na voz.

## 6. Resultados

### Automáticos (modelos e serviços simulados)
536 aprovados, repetidos 3 vezes sem falha. flake8 sem apontamentos nos arquivos do núcleo, nos três
alterados e nos testes novos.

### Reais
| O quê | Resultado |
|---|---|
| Notícias, Wikipédia e previsão, pela internet, através do núcleo | Responderam nos dois canais (8 e 3 links; previsão de Brasília) |
| Executável de teste: autoteste | Aprovado |
| Executável de teste: abertura com dados temporários | "Simão (homologação)", log gravado |
| Início automático | Continua em `dist\Simao\Simao.exe` |
| Executável de produção | Mesmo hash (`89329df8…88dc`) |

Executável de teste: `D:\DOC\Simao\build\etapa2a\dist\Simao\Simao.exe`
SHA-256: `bba74f6ac8dc154074d86f2585a6efacdd0f2457b91374bdf63ce1ebcfbc7f81`

## 7. Problemas encontrados

Nenhum teste falhou depois da migração. Duas sobras de estilo (importação sem uso e linha longa) foram
corrigidas.

### Diferenças de comportamento (casos que só um modelo mal comportado produz)
- Parâmetro em lista ou objeto agora é recusado; antes virava texto sem sentido.
- Parâmetro acima de 20.000 caracteres (200.000 nos que recebem o pedido inteiro) é recusado.
- Parâmetros não declarados são descartados.
- Um fato a lembrar passa pela mesma conferência antes de ser gravado.

## 8. Riscos e limitações

- **Uma ferramenta enxerga a conversa inteira**, inclusive a configuração com as chaves. Os metadados não
  a confinam. Antes de aceitar módulos de terceiros, a 2B precisa entregar só os serviços que cada
  ferramenta declarar.
- Permissões, risco e confirmação são declarativos: **nada novo é bloqueado**.
- Proteção contra ordens vindas da internet depende de a ferramenta marcar `de_fora`.
- Prazo, repetição e bloqueio continuam só na voz, como antes.
- A auditoria tem a interface, mas ninguém grava os eventos.
- O texto continua sem "function calling"; `esquema_openai` não está em uso.

## 9. Pendências

| Pendência | Impede aprovar? |
|---|---|
| Conversa por texto com a Nvidia e o Gemini reais, usando ações | **Sim** |
| Conversa ao vivo com o Gemini real, usando funções | **Sim** |
| Escolher onde os eventos de auditoria serão guardados | Não; etapa 2B |
| Entregar a cada ferramenta só os serviços declarados | Não; etapa 2B |

### Roteiro do teste manual
Feche o Simão antes. Abra o executável de teste, que usa `%APPDATA%\Simao-homologacao`.

| # | Faça, por texto e depois por voz | Deve acontecer | Ok? |
|---|---|---|---|
| 1 | "Quais as notícias?" | Resumo com links | |
| 2 | "Vai chover amanhã?" | Previsão | |
| 3 | "Pesquise gatos no Google" e depois "o que tem nessa página?" | Pesquisa e resumo | |
| 4 | "Abra a pasta downloads" | Abre | |
| 5 | "Marque dentista amanhã às 10h", "o que tenho marcado?", "desmarque" | Marca, lista, apaga | |
| 6 | "Lembre que gosto de café" | Aparece na memória | |
| 7 | Uma conta difícil | Avisa que vai pensar e responde | |
| 8 | "Ligar o acesso remoto" (se instalado) | Pede confirmação na tela | |
| 9 | "Me chame de Bia" (só texto) | Muda o nome | |

## 10. Parecer técnico

**Construção concluída; aguardando teste com a IA real.** A arquitetura está pronta para a 2B pelo ponto
`autorizar`, pelos metadados e por `observar`. A Etapa 2B não foi iniciada e segue bloqueada.
