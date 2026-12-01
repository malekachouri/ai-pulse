"""What counts as an AI component, how attacks are typed, and the OWASP guidance that prevents them.

Everything here is curated and static (no AI): add a component or a rule here and raise VERSION, and the
hourly classification task re-tags every collected CVE.

Prevention steps are condensed from the OWASP Top 10 for LLM Applications 2025 and the OWASP API Security
Top 10 2023, read from OWASP's own repositories on 2026-11-30. Each guidance entry links to the page it
comes from; keep the wording faithful when editing.
"""

from dataclasses import dataclass, field

VERSION = 1  # raise when a rule below changes: every CVE is classified again

LLM_TOP10 = (
    "https://github.com/OWASP/www-project-top-10-for-large-language-model-applications/blob/main/2_0_vulns/"
)
API_TOP10 = "https://github.com/OWASP/API-Security/blob/master/editions/2023/en/"


@dataclass(frozen=True)
class Component:
    id: str
    label: str
    group: str  # api | framework | server | agent | platform | other
    packages: frozenset[tuple[str, str]] = frozenset()  # (ecosystem, name) as in GitHub advisories
    package_prefixes: tuple[str, ...] = ()  # e.g. "@langchain/" (any ecosystem)
    cpe: frozenset[tuple[str, str]] = frozenset()  # (vendor, product) in NVD CPE names
    terms: tuple[str, ...] = ()  # whole words or phrases in the CVE description (case-insensitive)


def _p(*pairs: str) -> frozenset[tuple[str, str]]:
    return frozenset(tuple(p.split(":", 1)) for p in pairs)  # type: ignore[misc]


COMPONENTS: tuple[Component, ...] = (
    Component("openai", "OpenAI API & SDKs", "api", _p("pip:openai", "npm:openai"),
              terms=("openai api", "openai sdk", "openai-python")),
    Component("anthropic", "Anthropic API & SDKs", "api", _p("pip:anthropic", "npm:@anthropic-ai/sdk"),
              terms=("anthropic api", "anthropic sdk", "claude api")),
    Component("ollama", "Ollama", "server", _p("go:github.com/ollama/ollama"), cpe=_p("ollama:ollama"),
              terms=("ollama",)),
    Component("vllm", "vLLM", "server", _p("pip:vllm"), cpe=_p("vllm:vllm", "vllm-project:vllm"),
              terms=("vllm",)),
    Component("llama_cpp", "llama.cpp", "server", _p("pip:llama-cpp-python"),
              cpe=_p("ggerganov:llama.cpp", "ggml:llama.cpp"), terms=("llama.cpp",)),
    Component("triton", "NVIDIA Triton Inference Server", "server", cpe=_p("nvidia:triton_inference_server"),
              terms=("triton inference server",)),
    Component("litellm", "LiteLLM (LLM API proxy)", "api", _p("pip:litellm"), cpe=_p("berriai:litellm"),
              terms=("litellm",)),
    Component("langchain", "LangChain", "framework",
              _p("pip:langchain", "pip:langchain-core", "pip:langchain-community",
                 "pip:langchain-experimental", "npm:langchain"),
              package_prefixes=("@langchain/", "langchain-"), cpe=_p("langchain:langchain"),
              terms=("langchain",)),
    Component("llamaindex", "LlamaIndex", "framework", _p("pip:llama-index", "pip:llama_index"),
              package_prefixes=("llama-index-",), cpe=_p("llamaindex:llamaindex", "run-llama:llama_index"),
              terms=("llamaindex", "llama_index", "llama-index")),
    Component("huggingface", "Hugging Face libraries", "framework",
              _p("pip:transformers", "pip:huggingface-hub", "pip:diffusers", "pip:text-generation"),
              cpe=_p("huggingface:transformers", "huggingface:text_generation_inference"),
              terms=("hugging face",)),
    Component("mcp", "MCP servers & SDKs", "agent", _p("pip:mcp"),
              package_prefixes=("@modelcontextprotocol/",), terms=("model context protocol", "mcp server")),
    Component("gradio", "Gradio", "platform", _p("pip:gradio"), cpe=_p("gradio_project:gradio"),
              terms=("gradio",)),
    Component("mlflow", "MLflow", "platform", _p("pip:mlflow"), cpe=_p("lfprojects:mlflow"),
              terms=("mlflow",)),
    Component("ray", "Ray", "platform", _p("pip:ray"), cpe=_p("anyscale:ray")),
    Component("open_webui", "Open WebUI", "platform", _p("pip:open-webui"), cpe=_p("openwebui:open_webui"),
              terms=("open webui", "open-webui")),
    Component("llm_app", "Other LLM applications", "other",
              terms=("llm", "large language model", "prompt injection")),
)  # fmt: skip
COMPONENT_BY_ID = {c.id: c for c in COMPONENTS}


@dataclass(frozen=True)
class Guidance:
    id: str  # OWASP id, e.g. LLM01:2025
    title: str
    url: str
    steps: tuple[str, ...]


GUIDANCE: dict[str, Guidance] = {g.id: g for g in (
    Guidance("LLM01:2025", "Prompt Injection", LLM_TOP10 + "LLM01_PromptInjection.md", (
        "Constrain the model's behaviour in the system prompt: its role, its limits, and to ignore attempts "
        "to change its core instructions.",
        "Define the expected output format and validate it with deterministic code; ask for sources.",
        "Filter inputs and outputs for content that is not allowed.",
        "Least privilege: give the application its own API tokens, handled in code, never to the model.",
        "Require human approval for high-risk actions.",
        "Separate and clearly mark untrusted external content.",
        "Test regularly with adversarial attacks, treating the model as an untrusted user.",
    )),
    Guidance("LLM02:2025", "Sensitive Information Disclosure",
             LLM_TOP10 + "LLM02_SensitiveInformationDisclosure.md", (
        "Sanitize or mask sensitive data before it reaches the model or its training data.",
        "Validate inputs strictly to detect and filter sensitive data.",
        "Enforce strict, least-privilege access to sensitive data, and limit the model's external data "
        "sources.",
        "Keep the system prompt and internal configuration out of users' reach.",
        "Tell users not to enter sensitive information, and be clear about data retention and use.",
    )),
    Guidance("LLM03:2025", "Supply Chain", LLM_TOP10 + "LLM03_SupplyChain.md", (
        "Use only trusted suppliers and models from verifiable sources; check integrity with signatures "
        "and file hashes.",
        "Scan, manage and patch vulnerable or outdated components (OWASP A06:2021).",
        "Keep a signed, up-to-date inventory of components (SBOM) to spot new vulnerabilities quickly.",
        "Have a patching policy and rely on maintained versions of APIs and models.",
    )),
    Guidance("LLM05:2025", "Improper Output Handling", LLM_TOP10 + "LLM05_ImproperOutputHandling.md", (
        "Zero trust: treat the model like any other user and validate its responses before they reach "
        "backend functions.",
        "Encode model output for where it is used (HTML for web pages, escaping for SQL).",
        "Use parameterized queries for every database operation that involves model output.",
        "Use a strict Content Security Policy against XSS from generated content.",
        "Log and monitor model outputs for unusual patterns.",
    )),
    Guidance("LLM06:2025", "Excessive Agency", LLM_TOP10 + "LLM06_ExcessiveAgency.md", (
        "Give agents only the extensions (tools) they need, each with the minimum functions and permissions.",
        "Avoid open-ended tools such as running shell commands or fetching any URL.",
        "Run actions in the user's own security context, with the minimum scope.",
        "Require a human to approve high-impact actions.",
        "Check authorization in the downstream systems, not by asking the model.",
        "Log tool activity and rate-limit actions to limit damage.",
    )),
    Guidance("LLM10:2025", "Unbounded Consumption", LLM_TOP10 + "LLM10_UnboundedConsumption.md", (
        "Validate inputs so they cannot exceed reasonable size limits.",
        "Apply rate limits and per-user quotas.",
        "Set timeouts and throttle resource-intensive operations.",
        "Restrict the model's access to network resources, internal services and APIs.",
        "Monitor resource use and limit queued actions; degrade gracefully under load.",
    )),
    Guidance("API1:2023", "Broken Object Level Authorization",
             API_TOP10 + "0xa1-broken-object-level-authorization.md", (
        "Check in every function that the signed-in user may act on the requested record.",
        "Prefer random, unpredictable IDs (GUIDs) for records.",
        "Write tests for the authorization checks, and do not deploy changes that fail them.",
    )),
    Guidance("API2:2023", "Broken Authentication", API_TOP10 + "0xa2-broken-authentication.md", (
        "Know every authentication flow of the API, and use standards: do not build your own token "
        "generation or password storage.",
        "Protect login and password-recovery endpoints against brute force (stricter rate limits, lockout).",
        "Use multi-factor authentication where possible, and re-authenticate for sensitive operations.",
        "API keys authenticate API clients, not users.",
    )),
    Guidance("API4:2023", "Unrestricted Resource Consumption",
             API_TOP10 + "0xa4-unrestricted-resource-consumption.md", (
        "Limit memory, CPU and processes (for example with containers).",
        "Set maximum sizes for every parameter and payload, and limit the number of records returned.",
        "Rate-limit clients, more strictly on expensive operations.",
        "Set spending limits, or billing alerts, for every paid API integration.",
    )),
    Guidance("API5:2023", "Broken Function Level Authorization",
             API_TOP10 + "0xa5-broken-function-level-authorization.md", (
        "Deny by default: grant access to each function explicitly, per role.",
        "Put administrative functions behind authorization checks based on the user's role.",
        "Review endpoints for function-level authorization flaws.",
    )),
    Guidance("API7:2023", "Server Side Request Forgery", API_TOP10 + "0xa7-server-side-request-forgery.md", (
        "Isolate the component that fetches remote resources from the internal network.",
        "Use allow lists of remote origins, URL schemes, ports and media types.",
        "Disable HTTP redirects, and use a well-tested URL parser.",
        "Validate all client-supplied input, and do not send raw responses back to clients.",
    )),
    Guidance("API8:2023", "Security Misconfiguration", API_TOP10 + "0xa8-security-misconfiguration.md", (
        "Use a repeatable hardening process, and review configurations across the whole stack.",
        "Use TLS for all communication, internal APIs included.",
        "Allow only the HTTP methods and content types each endpoint needs; set a proper CORS policy and "
        "security headers.",
        "Enforce response schemas, errors included, so stack traces never reach clients.",
    )),
    Guidance("API10:2023", "Unsafe Consumption of APIs", API_TOP10 + "0xaa-unsafe-consumption-of-apis.md", (
        "Assess the API security of the providers you integrate.",
        "Use TLS for every API interaction.",
        "Validate and sanitize data received from integrated APIs before using it.",
        "Do not follow redirects blindly: allow-list the locations an API may redirect to.",
    )),
)}  # fmt: skip


@dataclass(frozen=True)
class AttackType:
    id: str
    label: str
    summary: str
    cwes: frozenset[str]
    terms: tuple[str, ...] = ()
    guidance: tuple[str, ...] = field(default=())


ATTACK_TYPES: tuple[AttackType, ...] = (
    AttackType("prompt_injection", "Prompt injection",
               "Crafted text makes the model ignore its instructions or misuse its tools.",
               frozenset({"CWE-1427"}), ("prompt injection", "jailbreak"), ("LLM01:2025", "LLM06:2025")),
    AttackType("code_execution", "Injection & code execution",
               "Untrusted input, model output included, runs as code, commands, queries or scripts.",
               frozenset({"CWE-74", "CWE-77", "CWE-78", "CWE-79", "CWE-89", "CWE-94", "CWE-95", "CWE-917",
                          "CWE-1336"}),
               ("remote code execution", "arbitrary code execution", "command injection", "code injection"),
               ("LLM05:2025", "LLM06:2025")),
    AttackType("supply_chain", "Unsafe models & dependencies",
               "Loading an untrusted model file or package runs its code (for example pickle "
               "deserialization).",
               frozenset({"CWE-494", "CWE-502", "CWE-829"}), ("deserialization", "pickle"), ("LLM03:2025",)),
    AttackType("ssrf", "Server-side request forgery",
               "The server is made to call internal or attacker-chosen URLs.",
               frozenset({"CWE-918"}), ("server-side request forgery", "ssrf"), ("API7:2023", "API10:2023")),
    AttackType("data_exposure", "Secrets & data exposure",
               "API keys, prompts, conversations or other sensitive data leak.",
               frozenset({"CWE-200", "CWE-201", "CWE-209", "CWE-312", "CWE-319", "CWE-359", "CWE-522",
                          "CWE-532", "CWE-538", "CWE-798"}),
               ("information disclosure", "sensitive information"), ("LLM02:2025",)),
    AttackType("broken_auth", "Broken authentication",
               "Endpoints can be used without valid credentials.",
               frozenset({"CWE-287", "CWE-288", "CWE-290", "CWE-306", "CWE-307", "CWE-384", "CWE-521",
                          "CWE-613", "CWE-1390"}),
               ("authentication bypass", "missing authentication"), ("API2:2023",)),
    AttackType("broken_access", "Broken access control",
               "Users reach data or functions that belong to others or to administrators.",
               frozenset({"CWE-269", "CWE-276", "CWE-284", "CWE-285", "CWE-639", "CWE-732", "CWE-862",
                          "CWE-863"}),
               ("authorization bypass", "privilege escalation", "idor"), ("API1:2023", "API5:2023")),
    AttackType("resource_exhaustion", "Denial of service & cost abuse",
               "Requests exhaust CPU, memory, GPU or paid API quota.",
               frozenset({"CWE-248", "CWE-400", "CWE-404", "CWE-409", "CWE-617", "CWE-674", "CWE-770",
                          "CWE-789", "CWE-834", "CWE-835", "CWE-1333"}),
               ("denial of service",), ("LLM10:2025", "API4:2023")),
    AttackType("memory_corruption", "Memory corruption",
               "Malformed input (a model file, a prompt, a request) corrupts memory in native code: "
               "crashes or code execution.",
               frozenset({"CWE-119", "CWE-120", "CWE-122", "CWE-125", "CWE-129", "CWE-190", "CWE-191",
                          "CWE-195", "CWE-416", "CWE-476", "CWE-787"}),
               ("buffer overflow", "out-of-bounds", "use-after-free"), ("LLM03:2025",)),
    AttackType("path_traversal", "File access & path traversal",
               "Requests read, write or upload files outside the intended folder.",
               frozenset({"CWE-22", "CWE-23", "CWE-36", "CWE-59", "CWE-73", "CWE-434"}),
               ("path traversal", "directory traversal", "arbitrary file"),
               ("LLM03:2025", "LLM06:2025")),
    AttackType("misconfiguration", "Insecure defaults & configuration",
               "Unsafe default settings, permissive CORS or missing security headers.",
               frozenset({"CWE-16", "CWE-693", "CWE-942", "CWE-1004", "CWE-1188"}),
               ("insecure default", "cors"), ("API8:2023",)),
)  # fmt: skip
ATTACK_BY_ID = {a.id: a for a in ATTACK_TYPES}

# Guidance for any AI API integration, whatever the attack: shown at the top of the page.
GENERAL_GUIDANCE = ("API10:2023", "LLM02:2025", "LLM10:2025")
