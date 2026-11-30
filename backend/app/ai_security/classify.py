"""Tag a CVE with the AI components it affects and its attack types, recording why each one matched.

Components match, in order of strength: an affected package (GitHub advisory), an affected product (NVD CPE),
or a whole-word mention in the description. Attack types match a CWE id or a phrase in the description.
A CVE with no AI component gets no attack types: it is not an AI API vulnerability.
"""

import re
from dataclasses import dataclass, field
from functools import cache
from typing import Any

from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.ai_security.catalog import ATTACK_TYPES, COMPONENTS, VERSION, Component


@dataclass
class Classification:
    components: list[str] = field(default_factory=list)
    attack_types: list[str] = field(default_factory=list)
    basis: dict[str, str] = field(default_factory=dict)  # id -> why it matched
    version: int = VERSION


@cache
def _term_re(term: str) -> re.Pattern[str]:
    # Whole words: "llm" matches "LLM-based" but not "allmost"; dots and hyphens inside terms are literal.
    return re.compile(rf"(?<![a-z0-9]){re.escape(term)}(?![a-z0-9])", re.IGNORECASE)


def _first_term(text: str, terms: tuple[str, ...]) -> str | None:
    return next((t for t in terms if _term_re(t).search(text)), None)


def product_match(c: Component, products: list[dict[str, Any]]) -> str | None:
    for p in products:
        name = str(p.get("product") or "").lower()
        eco = str(p.get("ecosystem") or "").lower()
        vendor = str(p.get("vendor") or "").lower()
        if eco and name:
            if (eco, name) in c.packages or any(name.startswith(x) for x in c.package_prefixes):
                return f"affected package {eco}/{name}"
        elif vendor and name and (vendor, name) in c.cpe:
            return f"affected product {vendor}:{name} (NVD CPE)"
    return None


def classify(
    description: str | None, cwe_ids: list[str] | None, products: list[dict[str, Any]] | None
) -> Classification:
    text = description or ""
    out = Classification()
    for c in COMPONENTS:
        why = product_match(c, products or [])
        if why is None and (term := _first_term(text, c.terms)):
            why = f'description mentions "{term}"'
        if why:
            out.components.append(c.id)
            out.basis[c.id] = why
    if "llm_app" in out.components and len(out.components) > 1:
        out.components.remove("llm_app")  # a named component already says what it is
        out.basis.pop("llm_app")
    if not out.components:
        return out
    cwes = set(cwe_ids or [])
    for a in ATTACK_TYPES:
        hit = sorted(cwes & a.cwes)
        if hit:
            out.attack_types.append(a.id)
            out.basis[a.id] = ", ".join(hit)
        elif term := _first_term(text, a.terms):
            out.attack_types.append(a.id)
            out.basis[a.id] = f'description mentions "{term}"'
    return out


def apply(v: Any) -> bool:
    """Set the classification columns on a SecurityVulnerability; True when they changed."""
    c = classify(v.description, v.cwe_ids, v.affected_products)
    before = (v.ai_components, v.ai_attack_types, v.ai_match, v.ai_class_version)
    v.ai_components = c.components
    v.ai_attack_types = c.attack_types
    v.ai_match = c.basis or None
    v.ai_class_version = c.version
    return before != (v.ai_components, v.ai_attack_types, v.ai_match, v.ai_class_version)


async def classify_pending(session: AsyncSession, batch: int = 1000, max_batches: int = 20) -> int:
    """Classify CVEs never classified, or classified by older rules. Commits each batch; returns the count."""
    from app.models import SecurityVulnerability as V

    done = 0
    for _ in range(max_batches):
        rows = (
            await session.scalars(
                select(V).where(or_(V.ai_class_version.is_(None), V.ai_class_version < VERSION))
                .order_by(V.id).limit(batch)
            )
        ).all()  # fmt: skip
        for v in rows:
            apply(v)
        await session.commit()
        done += len(rows)
        if len(rows) < batch:
            break
    return done
