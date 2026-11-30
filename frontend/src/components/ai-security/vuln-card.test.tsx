import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { PreventionGuide } from "@/components/ai-security/prevention-guide";
import { AISecurityCard, preventionFor } from "@/components/ai-security/vuln-card";
import { TooltipProvider } from "@/components/ui/tooltip";
import type { AISecurityGuide, AISecurityVuln } from "@/lib/types";

const guide: AISecurityGuide = {
  source: "OWASP Top 10 for LLM Applications 2025 and OWASP API Security Top 10 2023 (condensed)",
  general: ["API10:2023"],
  guidance: [
    { id: "API7:2023", title: "Server Side Request Forgery", url: "https://github.com/OWASP/API-Security/blob/master/x.md", steps: ["Disable HTTP redirects."] },
    { id: "API10:2023", title: "Unsafe Consumption of APIs", url: "https://github.com/OWASP/API-Security/blob/master/y.md", steps: ["Use TLS."] },
    { id: "LLM03:2025", title: "Supply Chain", url: "javascript:alert(1)", steps: ["Verify model files."] },
  ],
  attack_types: [
    { id: "ssrf", label: "Server-side request forgery", summary: "Calls internal URLs.", cwes: ["CWE-918"], guidance: ["API7:2023", "API10:2023"] },
    { id: "supply_chain", label: "Unsafe models & dependencies", summary: "Loads untrusted code.", cwes: ["CWE-502"], guidance: ["LLM03:2025"] },
  ],
  components: [{ id: "vllm", label: "vLLM", group: "server" }],
};

const v: AISecurityVuln = {
  id: "1", article_id: null, cve_id: "CVE-2099-3000", description: "SSRF in the image loader.", cvss_score: 8.6,
  cvss_version: "3.1", severity: "high", cwe_ids: ["CWE-918"], known_exploited: true, kev_due_date: "2099-01-01",
  patch_available: true, remediation: "GitHub Security Advisory GHSA-x: upgrade vllm to 0.9.0 or later.",
  published_at: "2099-01-01T00:00:00Z", last_modified_at: null, nvd_url: "https://nvd.nist.gov/vuln/detail/CVE-2099-3000",
  references: [{ url: "https://github.com/advisories/GHSA-x", source: "GitHub Advisory" }],
  components: [{ id: "vllm", label: "vLLM", why: "affected package pip/vllm", match: "package" }, { id: "ollama", label: "Ollama", why: 'description mentions "ollama"', match: "description" }],
  attack_types: [{ id: "ssrf", label: "Server-side request forgery", why: "CWE-918", match: "cwe" }],
  affected: [{ name: "pip/vllm", vulnerable: "< 0.9.0", patched: "0.9.0", source: "GitHub advisory" }],
};

describe("AISecurityCard", () => {
  it("shows the facts, why each tag matched, the official fix and the OWASP prevention", () => {
    render(<TooltipProvider><AISecurityCard v={v} guide={guide} /></TooltipProvider>);
    expect(screen.getByRole("heading", { name: "CVE-2099-3000" })).toBeInTheDocument();
    expect(screen.getByText("Exploited in the wild")).toBeInTheDocument();
    expect(screen.getByText("vLLM")).toHaveAttribute("title", "Matched: affected package pip/vllm");
    // A description-only match is shown as a mention, not as an affected product.
    expect(screen.getByText("Mentions:")).toBeInTheDocument();
    expect(screen.getByText("Ollama")).toHaveAttribute("title", 'Matched: description mentions "ollama"');
    expect(screen.getByText(/upgrade vllm to 0.9.0/)).toBeInTheDocument();
    expect(screen.getByText("0.9.0")).toBeInTheDocument();
    fireEvent.click(screen.getByText("How to prevent this kind of attack"));
    expect(screen.getByText(/OWASP API7:2023 Server Side Request Forgery/)).toBeInTheDocument();
    expect(screen.getByText("Disable HTTP redirects.")).toBeInTheDocument();
    expect(screen.getByRole("link", { name: /NVD/ })).toHaveAttribute("href", v.nvd_url);
    expect(screen.getByRole("link", { name: /^github\.com/ })).toHaveAttribute("href", "https://github.com/advisories/GHSA-x");
  });

  it("collects guidance once per CVE and hides unsafe links", () => {
    const both = { attack_types: [...v.attack_types, { id: "supply_chain", label: "x", why: "CWE-502", match: "cwe" as const }, { id: "ssrf", label: "x", why: "x", match: "cwe" as const }] };
    expect(preventionFor(both, guide).map((g) => g.id)).toEqual(["API7:2023", "API10:2023", "LLM03:2025"]);
    expect(preventionFor(v, undefined)).toEqual([]);
    render(<PreventionGuide guide={guide} facets={{ total: 1, known_exploited: 1, critical_or_high: 1, new_last_30_days: 0, pending_classification: 0, components: [], attack_types: [{ id: "ssrf", label: "x", count: 3 }] }} />);
    expect(screen.getByText(/· 3 CVEs/)).toBeInTheDocument();
    expect(screen.getByText(/OWASP LLM03:2025 Supply Chain/).querySelector("a")).toBeNull(); // javascript: URL dropped
  });
});
