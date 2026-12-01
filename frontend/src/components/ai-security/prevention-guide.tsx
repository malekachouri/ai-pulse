"use client";

import { ShieldCheck } from "lucide-react";

import { GuidanceBlock } from "@/components/ai-security/vuln-card";
import { Card, CardContent } from "@/components/ui/card";
import type { AISecurityFacets, AISecurityGuide } from "@/lib/types";

/** How to prevent each attack type, for any project that uses AI APIs: OWASP guidance with links. */
export function PreventionGuide({ guide, facets }: { guide: AISecurityGuide; facets?: AISecurityFacets }) {
  const byId = new Map(guide.guidance.map((g) => [g.id, g]));
  const count = new Map((facets?.attack_types ?? []).map((a) => [a.id, a.count]));
  return (
    <section aria-labelledby="ai-prevention" className="mb-6">
      <Card>
        <CardContent className="space-y-3 pt-5">
          <h2 id="ai-prevention" className="flex items-center gap-1.5 text-base font-semibold">
            <ShieldCheck className="size-4 text-primary" aria-hidden /> How to prevent AI API attacks
          </h2>
          <p className="text-xs text-muted-foreground">
            For any project that calls AI APIs or runs models. From the {guide.source}; each step links to its source. Not AI-generated.
          </p>
          <div className="grid items-start gap-2 lg:grid-cols-2">
          <details className="rounded-lg border bg-muted/30 px-3 py-2 text-sm lg:col-span-2">
            <summary className="cursor-pointer font-medium">Every AI API integration</summary>
            <div className="mt-2 space-y-3">
              {guide.general.map((id) => byId.get(id)).map((g) => g && <GuidanceBlock key={g.id} g={g} />)}
            </div>
          </details>
          {guide.attack_types.map((a) => (
            <details key={a.id} className="rounded-lg border px-3 py-2 text-sm">
              <summary className="cursor-pointer">
                <span className="font-medium">{a.label}</span>
                {count.has(a.id) && <span className="text-xs text-muted-foreground"> · {count.get(a.id)} CVE{count.get(a.id) === 1 ? "" : "s"}</span>}
                <span className="block text-xs text-muted-foreground">{a.summary}</span>
              </summary>
              <div className="mt-2 space-y-3">
                {a.guidance.map((id) => byId.get(id)).map((g) => g && <GuidanceBlock key={g.id} g={g} />)}
                <p className="text-xs text-muted-foreground">Matched by {a.cwes.join(", ")} or the description.</p>
              </div>
            </details>
          ))}
          </div>
        </CardContent>
      </Card>
    </section>
  );
}
