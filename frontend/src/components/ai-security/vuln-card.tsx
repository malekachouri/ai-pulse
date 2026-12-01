"use client";

import { ExternalLink, ShieldCheck, TriangleAlert } from "lucide-react";

import { SeverityBadge } from "@/components/feed/badges";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent } from "@/components/ui/card";
import type { AISecurityGuidance, AISecurityGuide, AISecurityVuln } from "@/lib/types";
import { formatDateTime, safeUrl } from "@/lib/utils";

export function ExtLink({ href, children }: { href: string | null | undefined; children: React.ReactNode }) {
  const url = safeUrl(href);
  if (!url) return null;
  return (
    <a href={url} target="_blank" rel="noopener noreferrer" className="inline-flex items-center gap-1 text-primary-tint-fg underline-offset-2 hover:underline">
      {children} <ExternalLink className="size-3" aria-hidden />
    </a>
  );
}

/** A reference named by its website (NVD's "source" is the submitter's e-mail address). */
export function refLabel(url: string): string {
  try {
    return new URL(url).hostname.replace(/^www\./, "");
  } catch {
    return "Reference";
  }
}

/** One OWASP guidance entry: its steps and a link to the page they are condensed from. */
export function GuidanceBlock({ g }: { g: AISecurityGuidance }) {
  return (
    <div className="space-y-1">
      <p className="text-xs font-semibold">
        OWASP {g.id} {g.title} · <ExtLink href={g.url}>source</ExtLink>
      </p>
      <ul className="list-disc space-y-0.5 pl-5 text-xs">
        {g.steps.map((s) => <li key={s}>{s}</li>)}
      </ul>
    </div>
  );
}

/** The OWASP guidance that prevents this CVE's attack types, without repeats. */
export function preventionFor(v: Pick<AISecurityVuln, "attack_types">, guide: AISecurityGuide | undefined): AISecurityGuidance[] {
  if (!guide) return [];
  const byId = new Map(guide.guidance.map((g) => [g.id, g]));
  const ids = v.attack_types.flatMap((a) => guide.attack_types.find((t) => t.id === a.id)?.guidance ?? []);
  return [...new Set(ids)].map((id) => byId.get(id)).filter((g): g is AISecurityGuidance => !!g);
}

export function AISecurityCard({ v, guide }: { v: AISecurityVuln; guide?: AISecurityGuide }) {
  const id = `ai-vuln-${v.id}`;
  const prevention = preventionFor(v, guide);
  const affects = v.components.filter((c) => c.match !== "description");
  const mentions = v.components.filter((c) => c.match === "description");
  return (
    <section aria-labelledby={id}>
      <Card>
        <CardContent className="space-y-3 pt-5">
          <div className="flex flex-wrap items-center gap-x-3 gap-y-1.5">
            <h2 id={id} className="font-mono text-base font-semibold">{v.cve_id}</h2>
            <SeverityBadge severity={v.severity} basis={v.cvss_score != null ? `CVSS ${v.cvss_version ?? ""} ${v.cvss_score} (official)` : null} />
            {v.cvss_score != null && <Badge variant="outline">CVSS {v.cvss_score}</Badge>}
            {v.known_exploited && (
              <Badge className="border-red-500/40 bg-red-500/10 text-foreground" title="Listed in CISA's Known Exploited Vulnerabilities catalog">
                <TriangleAlert className="size-3" aria-hidden /> Exploited in the wild
              </Badge>
            )}
            {v.patch_available && <Badge variant="outline">Patch available</Badge>}
          </div>
          <p className="flex flex-wrap items-center gap-1.5 text-xs">
            {affects.length > 0 && <span className="font-medium">Affects:</span>}
            {affects.map((c) => <Badge key={c.id} variant="secondary" title={`Matched: ${c.why}`}>{c.label}</Badge>)}
            {mentions.length > 0 && (
              <span className={affects.length ? "ml-2 font-medium" : "font-medium"} title="Named in the description only: the CVE may be about another product that uses it">
                Mentions:
              </span>
            )}
            {mentions.map((c) => <Badge key={c.id} variant="outline" title={`Matched: ${c.why}`}>{c.label}</Badge>)}
            {v.attack_types.length > 0 && <span className="ml-2 font-medium">Attack:</span>}
            {v.attack_types.map((a) => <Badge key={a.id} variant="outline" title={`Matched: ${a.why}`}>{a.label}</Badge>)}
          </p>
          {v.description && <p className="line-clamp-4 whitespace-pre-line text-sm">{v.description}</p>}
          {(v.remediation || v.affected.length > 0) && (
            <div className="rounded-lg border bg-muted/30 px-3 py-2 text-sm">
              <p className="text-xs font-semibold">Fix (official sources)</p>
              {v.remediation && <p className="text-sm">{v.remediation}</p>}
              {v.affected.length > 0 && (
                <ul className="mt-1 space-y-0.5 text-xs">
                  {v.affected.map((a) => (
                    <li key={`${a.name}-${a.vulnerable}`}>
                      <span className="font-mono">{a.name}</span>
                      {a.vulnerable && <> · vulnerable {a.vulnerable}</>}
                      {a.patched && <> · patched in <span className="font-mono">{a.patched}</span></>}
                      <span className="text-muted-foreground"> ({a.source})</span>
                    </li>
                  ))}
                </ul>
              )}
            </div>
          )}
          {prevention.length > 0 && (
            <details className="rounded-lg border border-primary/30 bg-primary/5 px-3 py-2 text-sm">
              <summary className="cursor-pointer font-medium">
                <ShieldCheck className="mr-1 inline size-4 text-primary" aria-hidden />
                How to prevent this kind of attack
              </summary>
              <div className="mt-2 space-y-3">
                {prevention.map((g) => <GuidanceBlock key={g.id} g={g} />)}
                <p className="text-xs text-muted-foreground">Condensed from OWASP (not AI-generated). Apply the fix above first.</p>
              </div>
            </details>
          )}
          <p className="flex flex-wrap gap-x-4 gap-y-1 text-xs">
            <ExtLink href={v.nvd_url}>NVD</ExtLink>
            {v.references.slice(0, 3).map((r, i) => <ExtLink key={`${i}-${r.url}`} href={r.url}>{refLabel(r.url)}</ExtLink>)}
          </p>
          <p className="text-xs text-muted-foreground">
            {v.published_at ? `Published ${formatDateTime(v.published_at)}` : "Publication date not given"}
            {v.cwe_ids.length > 0 && <> · {v.cwe_ids.join(", ")}</>}
            {v.kev_due_date && <> · CISA due date {v.kev_due_date}</>}
          </p>
        </CardContent>
      </Card>
    </section>
  );
}
