from typing import Annotated

from fastapi import APIRouter, Query

from app.api.deps import SessionDep
from app.schemas.ai_security import AISecurityFacets, AISecurityFilters, AISecurityGuide, AISecurityVulnOut
from app.schemas.common import ErrorResponse, Page
from app.services.ai_security import AISecurityService, guide

router = APIRouter(prefix="/ai-security", tags=["ai-security"], responses={400: {"model": ErrorResponse}})


@router.get("/vulnerabilities", response_model=Page[AISecurityVulnOut])
async def list_ai_vulnerabilities(
    session: SessionDep, f: Annotated[AISecurityFilters, Query()]
) -> Page[AISecurityVulnOut]:
    """Collected CVEs that affect AI APIs, SDKs, model servers or agent tools, with why each tag matched."""
    return await AISecurityService(session).list(f)


@router.get("/facets", response_model=AISecurityFacets)
async def ai_security_facets(session: SessionDep) -> AISecurityFacets:
    """Counts per AI component and attack type."""
    return await AISecurityService(session).facets()


@router.get("/guide", response_model=AISecurityGuide)
async def ai_security_guide() -> AISecurityGuide:
    """How to prevent each attack type: OWASP guidance (LLM Top 10 2025, API Security Top 10 2023)."""
    return guide()
