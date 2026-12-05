"""AI API security: CVEs tagged with the AI components they affect and their attack types; OWASP guidance."""

from datetime import timedelta

import pytest
from sqlalchemy import select

from app.ai_security import classify, classify_pending
from app.ai_security.catalog import ATTACK_TYPES, GENERAL_GUIDANCE, GUIDANCE, VERSION
from app.models import SecurityVulnerability
from app.models.enums import Severity
from tests import feature_data as fd
from tests.ingestion_helpers import MockHttp, ingest, js, make_source


# ------------------------------------------------------------------ classifier
def test_components_match_packages_products_and_whole_words():
    c = classify("Details.", ["CWE-918"], [{"ecosystem": "pip", "product": "langchain-community"}])
    assert c.components == ["langchain"] and c.attack_types == ["ssrf"]
    assert c.basis == {"langchain": "affected package pip/langchain-community", "ssrf": "CWE-918"}

    c = classify("Missing auth.", ["CWE-306"], [{"vendor": "ollama", "product": "ollama", "cpe": "x"}])
    assert c.components == ["ollama"] and c.basis["ollama"] == "affected product ollama:ollama (NVD CPE)"
    assert c.attack_types == ["broken_auth"]

    c = classify("An issue in Ollama before 0.1.34 allows path traversal via the digest field.", [], [])
    assert c.components == ["ollama"] and c.basis["ollama"] == 'description mentions "ollama"'
    assert (
        c.attack_types == ["path_traversal"]
        and c.basis["path_traversal"] == 'description mentions "path traversal"'
    )

    # Scoped npm packages by prefix; the generic "llm_app" is dropped when a named component matched.
    c = classify(
        "An LLM tool server.", [], [{"ecosystem": "npm", "product": "@modelcontextprotocol/server-git"}]
    )
    assert c.components == ["mcp"]


def test_generic_llm_apps_and_non_ai_cves():
    c = classify("A prompt injection in the LLM-based assistant lets attackers run shell commands.", [], [])
    assert c.components == ["llm_app"] and c.attack_types == ["prompt_injection"]
    # Whole words only: "allm" or "ollamas" in another word are not matches; no AI component = no attack type.
    for text in ("The smallmodel parser", "Allmighty CMS SSRF", "Rollamatic heap overflow"):
        assert classify(text, ["CWE-918"], []).components == []
    c = classify("SQL injection in a shop", ["CWE-89"], [{"ecosystem": "pip", "product": "openai-shop"}])
    assert c.components == [] and c.attack_types == []


def test_every_attack_type_has_owasp_guidance_from_the_catalog():
    for a in ATTACK_TYPES:
        assert a.guidance and all(g in GUIDANCE for g in a.guidance), a.id
    assert all(g in GUIDANCE for g in GENERAL_GUIDANCE)
    for g in GUIDANCE.values():
        assert g.url.startswith("https://github.com/OWASP/") and g.steps


# ------------------------------------------------------------------ collection and catch-up
async def test_collected_advisories_are_tagged_with_why(session_factory):
    url = "https://api.github.com/advisories"
    adv = {
        "ghsa_id": "GHSA-aaaa-bbbb-dddd", "cve_id": "CVE-2099-3000",
        "html_url": "https://github.com/advisories/GHSA-aaaa-bbbb-dddd",
        "summary": "SSRF in vLLM", "description": "The image URL is fetched without validation.",
        "severity": "high", "published_at": "2026-11-08T10:00:00Z", "updated_at": "2026-11-09T10:00:00Z",
        "withdrawn_at": None,
        "vulnerabilities": [{"package": {"ecosystem": "pip", "name": "vllm"}, "vulnerable_version_range": "< 0.9.0",
                             "first_patched_version": "0.9.0"}],
        "cwes": [{"cwe_id": "CWE-918"}], "references": [],
    }  # fmt: skip
    sid = await make_source(session_factory, "github_advisories", url, config={"ecosystems": ["pip"]})
    await ingest(session_factory, sid, MockHttp({url: js([adv])}))
    async with session_factory() as s:
        v = await s.scalar(
            select(SecurityVulnerability).where(SecurityVulnerability.cve_id == "CVE-2099-3000")
        )
    assert v.ai_components == ["vllm"] and v.ai_attack_types == ["ssrf"] and v.ai_class_version == VERSION
    assert v.ai_match == {"vllm": "affected package pip/vllm", "ssrf": "CWE-918"}


async def _vuln(s, cve: str, **kw):  # type: ignore[no-untyped-def]
    v = SecurityVulnerability(cve_id=cve, severity=kw.pop("severity", Severity.HIGH), **kw)
    s.add(v)
    return v


async def test_older_cves_are_classified_in_batches(session_factory):
    async with session_factory() as s:
        await _vuln(s, "CVE-2099-3100", description="Ollama exposes models without authentication.",
                    cwe_ids=["CWE-306"])  # fmt: skip
        await _vuln(s, "CVE-2099-3101", description="Buffer overflow in a printer driver.")
        await _vuln(s, "CVE-2099-3102", description="LiteLLM leaks API keys in logs.",
                            cwe_ids=["CWE-532"], ai_class_version=VERSION - 1)  # fmt: skip
        await _vuln(s, "CVE-2099-3103", description="Untouched", ai_class_version=VERSION,
                              ai_components=["openai"])  # fmt: skip
        await s.commit()
    async with session_factory() as s:
        assert await classify_pending(s, batch=1) == 3  # three batches of one; the current row is skipped
        assert await classify_pending(s) == 0
        rows = {v.cve_id: v for v in await s.scalars(select(SecurityVulnerability))}
    assert rows["CVE-2099-3100"].ai_components == ["ollama"] and rows["CVE-2099-3100"].ai_attack_types == [
        "broken_auth"
    ]
    assert rows["CVE-2099-3101"].ai_components == [] and rows["CVE-2099-3101"].ai_class_version == VERSION
    assert rows["CVE-2099-3102"].ai_components == ["litellm"] and rows["CVE-2099-3102"].ai_attack_types == [
        "data_exposure"
    ]
    assert rows["CVE-2099-3103"].ai_components == ["openai"]  # not reclassified


# ------------------------------------------------------------------ API
@pytest.fixture
async def ai_vulns(session_factory):  # type: ignore[no-untyped-def]
    async with session_factory() as s:
        rows = [
            await _vuln(s, "CVE-2099-4000", severity=Severity.CRITICAL, cvss_score=9.8, known_exploited=True,
                        description="Ollama allows remote code execution via a crafted model file.",
                        cwe_ids=["CWE-502"], published_at=fd.NOW - timedelta(days=2), patch_available=True,
                        affected_products=[{"vendor": "ollama", "product": "ollama", "cpe": "c",
                                            "versionEndExcluding": "0.1.34"},
                                           {"vendor": "other", "product": "thing", "cpe": "d"}],
                        remediation="Upgrade to 0.1.34.",
                        references=[{"url": "https://example.test/a", "source": "NVD"},
                                    {"url": "https://example.test/a", "source": "MITRE"}]),
            await _vuln(s, "CVE-2099-4001", severity=Severity.MEDIUM, cvss_score=5.3,
                        description="Prompt injection in an LLM chat widget.", published_at=fd.NOW - timedelta(days=90)),
            await _vuln(s, "CVE-2099-4002", severity=Severity.HIGH, description="Heap overflow in libpng.",
                        published_at=fd.NOW),
        ]  # fmt: skip
        await s.commit()
        await classify_pending(s)
    return rows


async def test_list_filters_and_shows_facts(client, ai_vulns):
    r = await client.get("/api/v1/ai-security/vulnerabilities")
    assert r.status_code == 200, r.text
    body = r.json()
    assert [i["cve_id"] for i in body["items"]] == ["CVE-2099-4000", "CVE-2099-4001"]  # libpng is not AI
    top = body["items"][0]
    assert top["components"] == [
        {
            "id": "ollama",
            "label": "Ollama",
            "why": "affected product ollama:ollama (NVD CPE)",
            "match": "product",
        }
    ]
    mention = body["items"][1]["components"][0]
    assert mention["id"] == "llm_app" and mention["match"] == "description"
    assert {a["id"] for a in top["attack_types"]} == {"code_execution", "supply_chain"}
    assert top["affected"] == [
        {"name": "ollama:ollama", "vulnerable": "< 0.1.34", "patched": None, "source": "NVD"}
    ]
    assert top["remediation"] == "Upgrade to 0.1.34." and top["nvd_url"].endswith("/CVE-2099-4000")
    assert top["references"] == [{"url": "https://example.test/a", "source": "NVD"}]  # same URL listed once

    async def cves(**params):  # type: ignore[no-untyped-def]
        resp = await client.get("/api/v1/ai-security/vulnerabilities", params=params)
        assert resp.status_code == 200, resp.text
        return [i["cve_id"] for i in resp.json()["items"]]

    assert await cves(component="llm_app") == ["CVE-2099-4001"]
    assert await cves(attack_type="prompt_injection") == ["CVE-2099-4001"]
    assert await cves(known_exploited="true") == ["CVE-2099-4000"]
    assert await cves(days=30) == ["CVE-2099-4000"]
    assert await cves(q="widget") == ["CVE-2099-4001"]
    assert await cves(sort="cvss_score") == ["CVE-2099-4001", "CVE-2099-4000"]
    bad = await client.get("/api/v1/ai-security/vulnerabilities", params={"component": "nope"})
    assert bad.status_code in (400, 422)


async def test_facets_and_guide(client, ai_vulns):
    f = (await client.get("/api/v1/ai-security/facets")).json()
    assert f["total"] == 2 and f["known_exploited"] == 1 and f["critical_or_high"] == 1
    assert f["new_last_30_days"] == 1 and f["pending_classification"] == 0
    assert {c["id"]: c["count"] for c in f["components"]} == {"ollama": 1, "llm_app": 1}

    g = (await client.get("/api/v1/ai-security/guide")).json()
    assert "OWASP" in g["source"] and g["general"] == list(GENERAL_GUIDANCE)
    by_id = {x["id"]: x for x in g["guidance"]}
    pi = next(a for a in g["attack_types"] if a["id"] == "prompt_injection")
    assert (
        pi["guidance"] == ["LLM01:2025", "LLM06:2025"] and by_id["LLM01:2025"]["title"] == "Prompt Injection"
    )
    assert by_id["API7:2023"]["url"].endswith("0xa7-server-side-request-forgery.md")


def test_hourly_classification_is_scheduled():
    from app.workers.celery_app import celery_app
    from app.workers.tasks import ai_security_classify

    entry = celery_app.conf.beat_schedule["ai-security-classify"]
    assert entry == {"task": ai_security_classify.name, "schedule": 3600.0}
