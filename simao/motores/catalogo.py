"""Os provedores homologados e os recusados, pelas páginas oficiais lidas em 30/12/2026.

Só entra quem tem uso gratuito que se renova e não cobra sem cartão. Exceção, por ordem do dono: a BytePlus,
de cota que não renova, e por isso a última da fila. As condições mudam: a data e a
fonte ficam aqui para conferir de novo. Integração nova é uma linha nova nesta lista.
"""
from dataclasses import dataclass
from typing import Callable


@dataclass(frozen=True)
class Provedor:
    id: str
    nome: str
    url: str
    modelos: dict  # texto, pensador e, se enxerga, visao
    cota: str  # o limite publicado; o restante de verdade só quando o provedor informa
    fonte: str
    aviso: str = ""  # o que o dono precisa saber antes de usar
    gratuito: Callable[[str], bool] = lambda modelo: True  # barra modelo pago antes de sair
    conta: bool = False  # além da chave, pede o identificador da conta


def _so_free(modelo: str) -> bool:
    return modelo.endswith(":free")


_REQUESTY = {"google/gemma-4-31b-it", "nvidia/nemotron-3-ultra-550b-a55b", "nvidia/nemotron-3.5-lightning-30b-a3b",
             "nvidia/nemotron-3-nano-omni-30b-a3b-reasoning"}
# os da lista oficial de 30/12/2026; a cota gratuita é por modelo
_BYTEPLUS = {"seed-2-0-mini-260428", "seed-2-0-pro-260328"}
_CF_PAGOS = ("@cf/moonshotai/", "@cf/zai-org/", "@cf/deepseek-ai/", "@cf/thinkingmachines/")
_SO_CONTA_GRATUITA = "Use uma conta sem cartão: com pagamento ligado nela, o provedor pode cobrar."

HOMOLOGADOS = {p.id: p for p in (
    Provedor("nvidia", "Nvidia", "https://integrate.api.nvidia.com/v1/chat/completions",
             # testados com chave real em 22/12/2026; o ultra dava 404 (27/12/2026)
             {"texto": "nvidia/nemotron-3-nano-omni-30b-a3b-reasoning",
              "pensador": "nvidia/nemotron-3.5-super-vl-120b-a12b",
              "visao": "nvidia/nemotron-3.5-super-vl-120b-a12b"},
             "Plano de avaliação gratuito, com limite por minuto", "https://build.nvidia.com/",
             "A Nvidia oferece o plano gratuito para avaliação."),
    Provedor("gemini", "Gemini", "https://generativelanguage.googleapis.com/v1beta/openai/chat/completions",
             {"texto": "gemini-flash-lite-latest", "pensador": "gemini-flash-latest",
              "visao": "gemini-flash-lite-latest"},
             "Limites por minuto e por dia, por modelo", "https://ai.google.dev/gemini-api/docs/rate-limits",
             "No plano gratuito o Google pode usar o que for enviado. " + _SO_CONTA_GRATUITA),
    Provedor("groq", "Groq", "https://api.groq.com/openai/v1/chat/completions",
             {"texto": "openai/gpt-oss-20b", "pensador": "openai/gpt-oss-120b"},
             "Por modelo: cerca de 10 pedidos por minuto e 100 por dia",
             "https://console.groq.com/docs/rate-limits", _SO_CONTA_GRATUITA),
    Provedor("openrouter", "OpenRouter", "https://openrouter.ai/api/v1/chat/completions",
             {"texto": "nvidia/nemotron-3-nano-omni-30b-a3b-reasoning:free",
              "pensador": "nvidia/nemotron-3-ultra-550b-a55b:free", "visao": "google/gemma-4-31b-it:free"},
             "50 pedidos por dia e 20 por minuto, só modelos :free",
             "https://openrouter.ai/docs/api-reference/limits",
             "Alguns provedores por trás dos modelos gratuitos registram o que recebem.", _so_free),
    Provedor("cloudflare", "Cloudflare", "https://api.cloudflare.com/client/v4/accounts/{conta}/ai/v1/chat/completions",
             {"texto": "@cf/openai/gpt-oss-20b", "pensador": "@cf/openai/gpt-oss-120b",
              "visao": "@cf/meta/llama-3.2-11b-vision-instruct"},
             "10.000 neurons por dia (zera às 00:00 UTC)",
             "https://developers.cloudflare.com/workers-ai/platform/pricing",
             "Só no plano Workers Free, que para no limite; no plano pago há cobrança.",
             lambda m: not m.startswith(_CF_PAGOS), conta=True),
    Provedor("requesty", "Requesty", "https://router.requesty.ai/v1/chat/completions",
             {"texto": "nvidia/nemotron-3-nano-omni-30b-a3b-reasoning",
              "pensador": "nvidia/nemotron-3-ultra-550b-a55b", "visao": "google/gemma-4-31b-it"},
             "200 pedidos por dia e 20 por minuto", "https://docs.requesty.ai/features/free-models.md",
             "Alguns provedores por trás usam os textos para treino.", _REQUESTY.__contains__),
    Provedor("cohere", "Cohere", "https://api.cohere.ai/compatibility/v1/chat/completions",
             {"texto": "command-r7b-12-2024", "pensador": "command-a-reasoning-08-2025",
              "visao": "command-a-vision-07-2025"},
             "Chave de avaliação: 1.000 chamadas por mês e 20 por minuto",
             "https://docs.cohere.com/docs/rate-limits", "A chave de avaliação não vale para uso comercial."),
    Provedor("sealion", "SEA-LION", "https://api.sea-lion.ai/v1/chat/completions",
             {"texto": "aisingapore/Qwen-SEA-LION-v5-27B", "pensador": "aisingapore/Qwen-SEA-LION-v5-27B"},
             "10 pedidos por minuto", "https://docs.sea-lion.ai/guides/inferencing/api.md",
             "Chave de teste; os termos permitem usar o conteúdo para melhorar o serviço."),
    Provedor("tokenharbor", "Token Harbor", "https://tokenharbor.ai/v1/chat/completions",
             {"texto": "deepseek-v4.1-flash:free", "pensador": "mimo-v2.6-flash:free"},
             "Franquia sem valor publicado, renovada a cada 7 dias; 60 por minuto",
             "https://tokenharbor.ai/faq",
             "Guarda as conversas gratuitas por até 24 meses, e a equipe pode lê-las. Não use com dados pessoais.",
             _so_free),
    Provedor("byteplus", "BytePlus (ByteDance)",
             "https://ark.ap-southeast.bytepluses.com/api/v3/chat/completions",
             {"texto": "seed-2-0-mini-260428", "pensador": "seed-2-0-pro-260328", "visao": "seed-2-0-mini-260428"},
             "500 mil tokens gratuitos por modelo; a documentação não diz que renovam",
             "https://ai.byteplus.com/ark/region:ap-southeast-1/docs/free-tokens-only-mode",
             'Antes de criar a chave, ligue "Free Tokens Only" na página de ativação dos modelos: sem isso, o que '
             "passar da cota é cobrado. O Simão não consegue conferir se está ligado.", _BYTEPLUS.__contains__),
)}

# nome, motivo, fonte: não contam como integração e não há código que os chame
RECUSADOS = (
    ("AIHubMix", "a cota que se renova só vale depois de um depósito de US$ 1", "https://aihubmix.com/models/free"),
    ("Routeway", "os termos pedem forma de pagamento para criar a conta", "https://routeway.ai/terms"),
    ("Kilo Gateway", "não publica o tamanho nem o período da cota gratuita",
     "https://kilo.ai/docs/gateway/usage-and-billing"),
    ("OVHcloud", "o acesso sem chave devolveu, em 30/12/2026, um limite de 1 pedido por modelo por ano",
     "https://docs.ovhcloud.com/en/guides/public-cloud/ai-machine-learning/ai-endpoints-capabilities"),
    ("LLM.Kiwi", "sem limites publicados e sem empresa identificada", "https://docs.llm.kiwi/limits.md"),
    ("OpenTyphoon", "treina com o que recebe e proíbe dados pessoais", "https://opentyphoon.ai/tac"),
    ("Pollinations", "respostas anônimas ficam em cache público e sem garantia de serviço",
     "https://github.com/pollinations/pollinations/blob/master/APIDOCS.md"),
    ("Puter", "a API compatível exige plano pago; o resto é só para JavaScript",
     "https://docs.puter.com/rate-limits-and-quotas/"),
)
