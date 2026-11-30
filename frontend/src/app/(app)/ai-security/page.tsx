"use client";

import { Search, ShieldHalf } from "lucide-react";
import { useEffect, useState } from "react";

import { PreventionGuide } from "@/components/ai-security/prevention-guide";
import { AISecurityCard } from "@/components/ai-security/vuln-card";
import { Pagination } from "@/components/feed/pagination";
import { PageHeader } from "@/components/layout/page-header";
import { EmptyState, ErrorState, ListSkeleton } from "@/components/states/states";
import { Input } from "@/components/ui/input";
import { NativeSelect } from "@/components/ui/native-select";
import { SEVERITY_LABEL } from "@/lib/labels";
import { useAISecurityFacets, useAISecurityGuide, useAISecurityVulns } from "@/lib/queries";

const PERIODS = [
  { value: "", label: "Any time" },
  { value: "30", label: "Last 30 days" },
  { value: "90", label: "Last 90 days" },
  { value: "365", label: "Last year" },
];
const SEVERITIES = ["critical", "high", "medium", "low"] as const;

function useDebounced<T>(value: T, ms = 300): T {
  const [v, setV] = useState(value);
  useEffect(() => {
    const t = setTimeout(() => setV(value), ms);
    return () => clearTimeout(t);
  }, [value, ms]);
  return v;
}

export default function AISecurityPage() {
  const [page, setPage] = useState(1);
  const [text, setText] = useState("");
  const [component, setComponent] = useState("");
  const [attack, setAttack] = useState("");
  const [severity, setSeverity] = useState("");
  const [exploited, setExploited] = useState("");
  const [days, setDays] = useState("");
  const q = useDebounced(text.trim());

  const facets = useAISecurityFacets();
  const guide = useAISecurityGuide();
  const list = useAISecurityVulns({
    page, page_size: 20, q: q || undefined, component: component || undefined, attack_type: attack || undefined,
    severity: severity || undefined, known_exploited: exploited || undefined, days: days || undefined,
  });
  const f = facets.data;
  const g = guide.data;
  const reset = (fn: (v: string) => void) => (e: React.ChangeEvent<HTMLSelectElement>) => { fn(e.target.value); setPage(1); };

  return (
    <>
      <PageHeader
        title="AI API Security"
        description="Vulnerabilities in AI APIs, SDKs, model servers and agent tools (OpenAI, Anthropic, Ollama, vLLM, LangChain, MCP…) from NVD, CISA KEV and GitHub advisories, with the official fix and how to prevent each kind of attack."
        icon={ShieldHalf}
      />
      {f && (
        <p className="mb-4 text-xs text-muted-foreground">
          {f.total} CVE{f.total === 1 ? "" : "s"} affect AI components · {f.critical_or_high} critical or high · {f.known_exploited} exploited in the wild · {f.new_last_30_days} published in the last 30 days
          {f.pending_classification > 0 && <> · {f.pending_classification} still to classify (done hourly)</>}
        </p>
      )}
      {g && <PreventionGuide guide={g} facets={f} />}
      <div className="mb-4 flex flex-wrap gap-2" role="search" aria-label="Filter AI API vulnerabilities">
        <div className="relative w-full sm:w-64">
          <Search className="pointer-events-none absolute left-2.5 top-1/2 size-4 -translate-y-1/2 text-muted-foreground" aria-hidden />
          <Input type="search" aria-label="Search CVE id or description" placeholder="Search…" className="pl-8" value={text} onChange={(e) => { setText(e.target.value); setPage(1); }} />
        </div>
        <NativeSelect aria-label="AI component" className="w-56" value={component} onChange={reset(setComponent)}>
          <option value="">All AI components</option>
          {g?.components.map((c) => {
            const n = f?.components.find((x) => x.id === c.id)?.count ?? 0;
            return <option key={c.id} value={c.id}>{c.label} ({n})</option>;
          })}
        </NativeSelect>
        <NativeSelect aria-label="Attack type" className="w-56" value={attack} onChange={reset(setAttack)}>
          <option value="">All attack types</option>
          {g?.attack_types.map((a) => <option key={a.id} value={a.id}>{a.label}</option>)}
        </NativeSelect>
        <NativeSelect aria-label="Severity" className="w-36" value={severity} onChange={reset(setSeverity)}>
          <option value="">Any severity</option>
          {SEVERITIES.map((s) => <option key={s} value={s}>{SEVERITY_LABEL[s]}</option>)}
        </NativeSelect>
        <NativeSelect aria-label="Exploitation" className="w-48" value={exploited} onChange={reset(setExploited)}>
          <option value="">Exploited or not</option>
          <option value="true">Exploited in the wild</option>
        </NativeSelect>
        <NativeSelect aria-label="Published" className="w-36" value={days} onChange={reset(setDays)}>
          {PERIODS.map((p) => <option key={p.value} value={p.value}>{p.label}</option>)}
        </NativeSelect>
      </div>
      {list.isLoading ? (
        <ListSkeleton rows={4} />
      ) : list.isError ? (
        <ErrorState error={list.error} onRetry={() => list.refetch()} />
      ) : !list.data?.items.length ? (
        <EmptyState
          icon={ShieldHalf}
          title={f && f.total === 0 ? "No AI vulnerabilities yet" : "Nothing matches these filters"}
          description={
            f && f.total === 0
              ? "CVEs come from NVD, CISA KEV and GitHub advisories and are classified every hour. The prevention guide above applies already."
              : "Try other filters."
          }
        />
      ) : (
        <>
          <p className="mb-2 text-xs text-muted-foreground" aria-live="polite">{list.data.total} result{list.data.total === 1 ? "" : "s"}</p>
          <div className="space-y-3">
            {list.data.items.map((v) => <AISecurityCard key={v.id} v={v} guide={g} />)}
          </div>
          <Pagination page={page} pages={list.data.pages} total={list.data.total} pageSize={list.data.page_size} onChange={setPage} />
        </>
      )}
    </>
  );
}
