"""AI API security: CVEs in AI APIs, SDKs, model servers and agent tools, with OWASP prevention guidance."""

import uuid
from datetime import date, datetime

from pydantic import BaseModel, Field, field_validator

from app.ai_security.catalog import ATTACK_BY_ID, COMPONENT_BY_ID
from app.models.enums import Severity
from app.schemas.intel import ListParams, _strip


class AISecurityFilters(ListParams):
    q: str | None = Field(None, max_length=200, description="CVE id or description text")
    component: list[str] | None = Field(None, description=f"Any of: {', '.join(COMPONENT_BY_ID)}")
    attack_type: list[str] | None = Field(None, description=f"Any of: {', '.join(ATTACK_BY_ID)}")
    severity: list[Severity] | None = None
    known_exploited: bool | None = None
    patch_available: bool | None = None
    days: int | None = Field(None, ge=1, le=3650, description="Published in the last N days")

    _q = field_validator("q")(_strip)

    @field_validator("component")
    @classmethod
    def _components(cls, v: list[str] | None) -> list[str] | None:
        if unknown := sorted(set(v or []) - set(COMPONENT_BY_ID)):
            raise ValueError(f"unknown component(s): {', '.join(unknown)}")
        return v

    @field_validator("attack_type")
    @classmethod
    def _attacks(cls, v: list[str] | None) -> list[str] | None:
        if unknown := sorted(set(v or []) - set(ATTACK_BY_ID)):
            raise ValueError(f"unknown attack type(s): {', '.join(unknown)}")
        return v


class Tag(BaseModel):
    id: str
    label: str
    why: str = Field(description="Why it matched: an affected package or product, a CWE, or a phrase")
    match: str = Field(
        description="package | product | cwe | description (a mention only, the weakest match)"
    )


class AffectedPackage(BaseModel):
    name: str = Field(description="ecosystem/package (GitHub advisory) or vendor:product (NVD)")
    vulnerable: str | None = Field(None, description="Vulnerable versions, as published")
    patched: str | None = Field(None, description="First patched version, as published")
    source: str


class AISecurityVulnOut(BaseModel):
    id: uuid.UUID
    article_id: uuid.UUID | None
    cve_id: str
    description: str | None
    cvss_score: float | None = Field(None, description="Official CVSS base score; null if not published")
    cvss_version: str | None
    severity: Severity
    cwe_ids: list[str]
    known_exploited: bool
    kev_due_date: date | None
    patch_available: bool | None
    remediation: str | None = Field(None, description="Fix from official sources only (vendor, CISA)")
    published_at: datetime | None
    last_modified_at: datetime | None
    nvd_url: str
    references: list[dict[str, object]]
    components: list[Tag]
    attack_types: list[Tag]
    affected: list[AffectedPackage] = Field(description="Affected AI packages and products, as published")


class FacetCount(BaseModel):
    id: str
    label: str
    count: int


class AISecurityFacets(BaseModel):
    total: int = Field(description="Collected CVEs that affect an AI component")
    known_exploited: int
    critical_or_high: int
    new_last_30_days: int
    pending_classification: int = Field(description="CVEs not classified yet (done hourly)")
    components: list[FacetCount]
    attack_types: list[FacetCount]


class GuidanceOut(BaseModel):
    id: str = Field(description="OWASP id, e.g. LLM01:2025")
    title: str
    url: str
    steps: list[str]


class AttackTypeOut(BaseModel):
    id: str
    label: str
    summary: str
    cwes: list[str]
    guidance: list[str]


class ComponentOut(BaseModel):
    id: str
    label: str
    group: str


class AISecurityGuide(BaseModel):
    source: str
    general: list[str] = Field(description="Guidance ids for any AI API integration")
    guidance: list[GuidanceOut]
    attack_types: list[AttackTypeOut]
    components: list[ComponentOut]
