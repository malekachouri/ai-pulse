"""AI API security queries: CVEs tagged by app/ai_security, with the facts behind each tag."""

from datetime import UTC, datetime, timedelta
from typing import Any

from sqlalchemy import Select, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.ai_security.catalog import (
    ATTACK_BY_ID,
    ATTACK_TYPES,
    COMPONENT_BY_ID,
    COMPONENTS,
    GENERAL_GUIDANCE,
    GUIDANCE,
    VERSION,
)
from app.ai_security.classify import product_match
from app.models import SecurityVulnerability as V
from app.models.enums import Severity
from app.repositories.base import SortSpec, contains_pattern, paginate
from app.repositories.intel import severity_rank
from app.schemas.ai_security import (
    AffectedPackage,
    AISecurityFacets,
    AISecurityFilters,
    AISecurityGuide,
    AISecurityVulnOut,
    AttackTypeOut,
    ComponentOut,
    FacetCount,
    GuidanceOut,
    Tag,
)
from app.schemas.common import Page

SORT = SortSpec(
    {"published_at": V.published_at, "cvss_score": V.cvss_score, "severity": severity_rank(V.severity),
     "last_modified_at": V.last_modified_at},
    default="-published_at", tiebreaker=V.id,
)  # fmt: skip
IS_AI = func.cardinality(V.ai_components) > 0
NVD = "https://nvd.nist.gov/vuln/detail/"


def _range(p: dict[str, Any]) -> str | None:
    parts = []
    for key, op in (("versionStartIncluding", ">="), ("versionStartExcluding", ">"),
                    ("versionEndIncluding", "<="), ("versionEndExcluding", "<")):  # fmt: skip
        if p.get(key):
            parts.append(f"{op} {p[key]}")
    if not parts and p.get("version"):
        parts.append(f"= {p['version']}")
    return ", ".join(parts) or None


def affected(v: V) -> list[AffectedPackage]:
    """The affected products that made a component match, as published (no version is inferred)."""
    out: dict[str, AffectedPackage] = {}
    for p in v.affected_products or []:
        if not any(product_match(COMPONENT_BY_ID[c], [p]) for c in v.ai_components if c in COMPONENT_BY_ID):
            continue
        if p.get("ecosystem"):
            item = AffectedPackage(name=f"{p['ecosystem']}/{p.get('product')}",
                                   vulnerable=p.get("vulnerable_range"), patched=p.get("patched"),
                                   source="GitHub advisory")  # fmt: skip
        else:
            item = AffectedPackage(name=f"{p.get('vendor')}:{p.get('product')}", vulnerable=_range(p),
                                   source="NVD")  # fmt: skip
        out.setdefault(f"{item.name}|{item.vulnerable}", item)
    return list(out.values())[:20]


def unique_refs(refs: list[dict[str, Any]] | None) -> list[dict[str, Any]]:
    """References by URL, first one kept: NVD lists the same URL once per source that submitted it."""
    seen: dict[str, dict[str, Any]] = {}
    for r in refs or []:
        if r.get("url"):
            seen.setdefault(r["url"], r)
    return list(seen.values())


def tag(id_: str, label: str, why: str) -> Tag:
    prefixes = {"affected package": "package", "affected product": "product", "description": "description"}
    kind = next((k for p, k in prefixes.items() if why.startswith(p)), "cwe")
    return Tag(id=id_, label=label, why=why, match=kind)


def to_out(v: V) -> AISecurityVulnOut:
    why = v.ai_match or {}
    return AISecurityVulnOut(
        id=v.id, article_id=v.article_id, cve_id=v.cve_id, description=v.description, cvss_score=v.cvss_score,
        cvss_version=v.cvss_version, severity=v.severity, cwe_ids=list(v.cwe_ids or []),
        known_exploited=v.known_exploited, kev_due_date=v.kev_due_date, patch_available=v.patch_available,
        remediation=v.remediation, published_at=v.published_at, last_modified_at=v.last_modified_at,
        nvd_url=NVD + v.cve_id, references=unique_refs(v.references)[:8],
        components=[tag(c, COMPONENT_BY_ID[c].label, why.get(c, ""))
                    for c in v.ai_components if c in COMPONENT_BY_ID],
        attack_types=[tag(a, ATTACK_BY_ID[a].label, why.get(a, ""))
                      for a in v.ai_attack_types if a in ATTACK_BY_ID],
        affected=affected(v),
    )  # fmt: skip


def guide() -> AISecurityGuide:
    return AISecurityGuide(
        source="OWASP Top 10 for LLM Applications 2025 and OWASP API Security Top 10 2023 (condensed)",
        general=list(GENERAL_GUIDANCE),
        guidance=[GuidanceOut(id=g.id, title=g.title, url=g.url, steps=list(g.steps))
                  for g in GUIDANCE.values()],
        attack_types=[AttackTypeOut(id=a.id, label=a.label, summary=a.summary, cwes=sorted(a.cwes),
                                    guidance=list(a.guidance)) for a in ATTACK_TYPES],
        components=[ComponentOut(id=c.id, label=c.label, group=c.group) for c in COMPONENTS],
    )  # fmt: skip


class AISecurityService:
    def __init__(self, session: AsyncSession, now: datetime | None = None) -> None:
        self.s = session
        self.now = now or datetime.now(UTC)

    def _filtered(self, f: AISecurityFilters) -> Select[tuple[V]]:
        stmt = select(V).where(IS_AI)
        if f.component:
            stmt = stmt.where(V.ai_components.overlap(f.component))
        if f.attack_type:
            stmt = stmt.where(V.ai_attack_types.overlap(f.attack_type))
        if f.severity:
            stmt = stmt.where(V.severity.in_(f.severity))
        if f.known_exploited is not None:
            stmt = stmt.where(V.known_exploited.is_(f.known_exploited))
        if f.patch_available is not None:
            stmt = stmt.where(V.patch_available.is_(f.patch_available))
        if f.days:
            stmt = stmt.where(V.published_at >= self.now - timedelta(days=f.days))
        if f.q:
            pattern = contains_pattern(f.q)
            cols = (V.cve_id, V.description)
            stmt = stmt.where(or_(*(c.ilike(pattern, escape="\\") for c in cols)))
        return stmt

    async def list(self, f: AISecurityFilters) -> Page[AISecurityVulnOut]:
        stmt = self._filtered(f)
        rows, total = await paginate(self.s, stmt, SORT.order_by(f.sort), f.paging.offset, f.page_size)
        return Page.build([to_out(v) for v in rows], total, f.paging)

    async def _counts(self, col: Any, labels: dict[str, str]) -> list[FacetCount]:
        tag = func.unnest(col).label("tag")
        sub = select(tag).where(IS_AI).subquery()
        rows = await self.s.execute(
            select(sub.c.tag, func.count()).group_by(sub.c.tag).order_by(func.count().desc(), sub.c.tag)
        )
        return [FacetCount(id=t, label=labels[t], count=n) for t, n in rows.tuples() if t in labels]

    async def facets(self) -> AISecurityFacets:
        row = (
            await self.s.execute(
                select(
                    func.count().filter(IS_AI),
                    func.count().filter(IS_AI, V.known_exploited.is_(True)),
                    func.count().filter(IS_AI, V.severity.in_([Severity.CRITICAL, Severity.HIGH])),
                    func.count().filter(IS_AI, V.published_at >= self.now - timedelta(days=30)),
                    func.count().filter(or_(V.ai_class_version.is_(None), V.ai_class_version < VERSION)),
                ).select_from(V)
            )
        ).one()
        return AISecurityFacets(
            total=row[0], known_exploited=row[1], critical_or_high=row[2], new_last_30_days=row[3],
            pending_classification=row[4],
            components=await self._counts(V.ai_components, {c.id: c.label for c in COMPONENTS}),
            attack_types=await self._counts(V.ai_attack_types, {a.id: a.label for a in ATTACK_TYPES}),
        )  # fmt: skip
