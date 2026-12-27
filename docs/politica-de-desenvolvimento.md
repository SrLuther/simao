# Política de desenvolvimento do Simão

Definida pelo proprietário em 26/12/2026. Vale para todas as etapas.

1. Cada etapa possui escopo delimitado.
2. Toda implementação exige testes e auditoria.
3. Toda etapa exige relatório técnico, em `docs/relatorios/`.
4. Pendências de construção, segurança ou funcionamento impedem a aprovação da etapa.
5. A etapa seguinte fica bloqueada até as pendências serem resolvidas e o proprietário aprovar expressamente.
6. Nenhuma publicação ou substituição da versão em uso pode ocorrer sem autorização.

## Na prática
- Commit, versão nova e troca do `dist\Simao` só com autorização.
- Para testar antes de aprovar: `.venv\Scripts\python ferramentas\compilar_homologacao.py`.
- Teste simulado não comprova o funcionamento real. O relatório separa um do outro e diz o que só uma pessoa pode conferir.
