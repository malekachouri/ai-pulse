# AI API Security

Vulnerabilities in **AI APIs, SDKs, model servers and agent tools**, with the official fix for each one and
**how to prevent each kind of attack**, for any project that calls AI APIs or runs models. Page: **AI API
Security** (`/ai-security`). API: `/api/v1/ai-security`. Code: `backend/app/ai_security/`.

No AI and no new data source: the CVEs AI Pulse already collects (NVD, CISA KEV, GitHub security advisories,
see [RADAR.md](RADAR.md)) are tagged with the AI components they affect and their attack type. Every tag
records why it matched, and every prevention step links to the OWASP page it comes from.

## What is tagged

**AI components** (`catalog.py`, `COMPONENTS`):

| Group | Components |
|---|---|
| AI APIs and proxies | OpenAI API & SDKs, Anthropic API & SDKs, LiteLLM |
| Model servers | Ollama, vLLM, llama.cpp, NVIDIA Triton Inference Server |
| Frameworks | LangChain, LlamaIndex, Hugging Face libraries |
| Agents | MCP servers & SDKs |
| Platforms | Gradio, MLflow, Ray, Open WebUI |
| Other | Other LLM applications (the description mentions an LLM or prompt injection) |

A component matches, from the strongest to the weakest:

1. an **affected package** in a GitHub advisory (`pip/vllm`, `npm/@langchain/core`, …);
2. an **affected product** in the NVD CPE configuration (`ollama:ollama`);
3. a whole-word **mention** in the description (`"ollama"`, `"model context protocol"`).

The page shows the first two as **Affects** and the third as **Mentions**, because a mention can come from a
CVE about another product that uses the component. Hover a tag to see why it matched. "Other LLM
applications" is dropped when a named component matched.

**Attack types** (`ATTACK_TYPES`), each matched by a CWE id or a phrase in the description, and only for CVEs
with an AI component:

| Attack type | Examples of CWEs | Prevention (OWASP) |
|---|---|---|
| Prompt injection | CWE-1427, "prompt injection" | LLM01, LLM06 |
| Injection & code execution | CWE-77, 78, 79, 89, 94, 1336 | LLM05, LLM06 |
| Unsafe models & dependencies | CWE-502 (deserialization), 494, 829 | LLM03 |
| Server-side request forgery | CWE-918 | API7, API10 |
| Secrets & data exposure | CWE-200, 312, 522, 532, 798 | LLM02 |
| Broken authentication | CWE-287, 306, 307 | API2 |
| Broken access control | CWE-284, 639, 862, 863 | API1, API5 |
| Denial of service & cost abuse | CWE-400, 770, 1333, 617 | LLM10, API4 |
| Memory corruption | CWE-787, 125, 190, 416, 476 | LLM03 (patch vulnerable components) |
| File access & path traversal | CWE-22, 434, 59 | LLM03, LLM06 |
| Insecure defaults & configuration | CWE-16, 942, 1188 | API8 |

**Prevention** (`GUIDANCE`) is condensed from the
[OWASP Top 10 for LLM Applications 2025](https://github.com/OWASP/www-project-top-10-for-large-language-model-applications/tree/main/2_0_vulns)
and the [OWASP API Security Top 10 2023](https://github.com/OWASP/API-Security/tree/master/editions/2023/en),
read from OWASP's own repositories on 2026-11-30. It is static text written by people, shown as "not
AI-generated", with a link to the page each step comes from. The page also shows the guidance for **every AI
API integration** (API10 Unsafe Consumption of APIs, LLM02 Sensitive Information Disclosure, LLM10 Unbounded
Consumption).

**The fix** shown on each CVE comes only from the official records: the remediation text (vendor advisory,
CISA required action) and the affected AI packages with their vulnerable and patched versions, exactly as
published. No version is inferred.

## When it runs

- On every collection: the ingestion writer tags each CVE it saves (`app/ingestion/writer.py`).
- Every hour: Celery Beat runs `aipulse.ai_security_classify`, which tags CVEs never classified or classified
  by older rules (up to 20 batches of 1,000 per run). The page says how many are still to classify.
- Now, for every pending CVE:

  ```bash
  docker compose exec api python -m app.cli ai-security-classify
  ```

To track another component or attack type, add it to `catalog.py` and raise `VERSION`: the hourly task then
classifies every CVE again.

## Checked on real data

On 2026-11-30, 523 real NVD CVEs were loaded through the NVD connector for the keywords ollama, langchain, vllm,
llama_index, litellm, mlflow, gradio, prompt injection, open-webui, llama.cpp, model context protocol, openai,
anthropic and pickle, plus nginx as a control group. Results:

- 379 were tagged as AI CVEs;
- none of the nginx CVEs were tagged;
- 33 AI CVEs had no attack type (mostly race conditions, CSRF and input-validation CWEs, which no OWASP item covers). They still appear in the list.

## API

| Method | Path | Notes |
|---|---|---|
| `GET` | `/api/v1/ai-security/vulnerabilities` | filters: `component`, `attack_type` (any of), `severity`, `known_exploited`, `patch_available`, `days` (published in the last N days), `q` (CVE id or description); `sort`: `-published_at` (default), `cvss_score`, `severity`, `last_modified_at`. Each item has `components` and `attack_types` with `why` and `match` (`package`, `product`, `cwe` or `description`), `affected` (AI packages with vulnerable and patched versions) and `remediation` |
| `GET` | `/api/v1/ai-security/facets` | totals, counts per component and attack type, CVEs still to classify |
| `GET` | `/api/v1/ai-security/guide` | the catalog: components, attack types and the OWASP guidance with links |

## Storage

Migration `0011` adds four columns to `security_vulnerabilities`:

- `ai_components` and `ai_attack_types`: text arrays, the first with a GIN index;
- `ai_match`: JSONB, why each tag matched;
- `ai_class_version`: the version of the rules that produced the tags.

The downgrade removes them.
