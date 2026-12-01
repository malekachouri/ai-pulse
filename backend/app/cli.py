"""Operational CLI.

    python -m app.cli create-admin --email admin@example.com
    python -m app.cli sources
    python -m app.cli ingest nvd-cve
    python -m app.cli sync-sources
    python -m app.cli ai-analyze --limit 200
    python -m app.cli reanalyse CVE-2026-12345
    python -m app.cli cleanup

The password is read from the ADMIN_PASSWORD env var or prompted interactively (never a CLI arg).
"""

import argparse
import asyncio
import getpass
import os
import re
import sys
import uuid
from collections.abc import Callable
from typing import TYPE_CHECKING

from pydantic import ValidationError

from app.core.config import get_settings
from app.db.session import create_engine, create_session_factory
from app.models.enums import RoleName
from app.schemas.auth import RegisterRequest
from app.services.auth import AuthService
from app.services.email import ConsoleEmailSender

if TYPE_CHECKING:
    from sqlalchemy.ext.asyncio import AsyncSession

    from app.ai.pipeline import PipelineStats
    from app.ai.providers import AIProviders

_CVE_RE = re.compile(r"^CVE-\d{4}-\d{4,}$", re.IGNORECASE)


RULES_HINT = "at least 12 characters, with 3 of: lowercase, uppercase, digit, symbol"


def _problems(exc: ValidationError) -> list[str]:
    """Validation messages without the rejected values: a password must never be printed."""
    out = []
    for e in exc.errors(include_input=False, include_url=False):
        field = ".".join(str(x) for x in e["loc"])
        out.append(f"{field}: {e['msg'].removeprefix('Value error, ')}")
    return out


def read_admin(
    email: str, full_name: str | None, prompt: Callable[[str], str] = getpass.getpass,
    env_password: str | None = None, attempts: int = 3,
) -> RegisterRequest | None:  # fmt: skip
    """Ask for the password twice until it meets the rules; ADMIN_PASSWORD is tried once, no prompt."""
    for _ in range(1 if env_password else attempts):
        if env_password:
            password = env_password
        else:
            password = prompt(f"Admin password ({RULES_HINT}): ")
            if prompt("Repeat the password: ") != password:
                print("The two passwords differ. Try again.", file=sys.stderr)
                continue
        try:
            return RegisterRequest(email=email, password=password, full_name=full_name)  # validates strength
        except ValidationError as exc:
            for problem in _problems(exc):
                print(problem, file=sys.stderr)
            if any(not p.startswith("password") for p in _problems(exc)):
                return None  # the e-mail address is wrong: asking for another password will not help
    return None


async def _create_admin(email: str, full_name: str | None) -> int:
    req = read_admin(email, full_name, env_password=os.environ.get("ADMIN_PASSWORD"))
    if req is None:
        print("No account created.", file=sys.stderr)
        return 2
    settings = get_settings()
    engine = create_engine(settings)
    async with create_session_factory(engine)() as session:
        user = await AuthService(session, settings, ConsoleEmailSender()).register(
            req.email, req.password, req.full_name, role=RoleName.ADMIN
        )
        await session.commit()
        print(f"Created admin {user.email} ({user.id})")
    await engine.dispose()
    return 0


async def _list_sources() -> None:
    from sqlalchemy import select

    from app.models import Source

    settings = get_settings()
    engine = create_engine(settings)
    async with create_session_factory(engine)() as s:
        for src in await s.scalars(select(Source).order_by(Source.slug)):
            state = "on " if src.enabled else "off"
            print(f"{state} {src.slug:32} {src.connector:20} every {src.poll_interval_minutes:>4} min  "
                  f"failures={src.consecutive_failures} last_ok={src.last_success_at}")  # fmt: skip
    await engine.dispose()


async def _ingest(slug: str) -> int:
    """Run one source now, in-process (no Celery). Exit code 1 if the run failed."""
    from sqlalchemy import select

    from app.ingestion.http import HttpClient
    from app.ingestion.runner import run_source
    from app.models import Source

    settings = get_settings()
    engine = create_engine(settings)
    factory = create_session_factory(engine)
    async with factory() as s:
        src = await s.scalar(select(Source).where(Source.slug == slug))
    if src is None:
        print(f"Unknown source '{slug}'")
        await engine.dispose()
        return 2
    http = HttpClient(block_private=not settings.ingestion_allow_private_hosts)
    try:
        job = await run_source(factory, src.id, settings, http, trigger="manual")
    finally:
        await http.aclose()
        await engine.dispose()
    if job is None:
        print("Skipped: source is already being ingested")
        return 0
    print(f"{slug}: {job.status.value} fetched={job.items_fetched} created={job.items_created} "
          f"updated={job.items_updated} skipped={job.items_skipped} requests={http.requests}")  # fmt: skip
    if job.error:
        print(f"  error: {job.error}")
    for e in (job.errors or [])[:5]:
        print(f"  - {e}")
    return 1 if job.status.value == "failed" else 0


async def _sync_sources() -> None:
    """Insert catalog sources that don't exist yet (never overwrites admin changes)."""
    from sqlalchemy import select

    from app.ingestion.catalog import DEFAULT_SOURCES
    from app.models import Source

    settings = get_settings()
    engine = create_engine(settings)
    async with create_session_factory(engine)() as s:
        existing = set(await s.scalars(select(Source.slug)))
        added = 0
        for src in DEFAULT_SOURCES:
            if src["slug"] not in existing:
                s.add(Source(**{k: v for k, v in src.items() if k != "live_check"}))
                added += 1
        await s.commit()
        print(f"Added {added} source(s)")
    await engine.dispose()


async def _ai_analyze(limit: int, llm_limit: int) -> int:
    """Run the AI pipeline once in-process (deterministic stages always; LLM/embeddings if configured)."""
    from app.ai.pipeline import AnalysisPipeline
    from app.ai.providers import build_providers

    settings = get_settings()
    engine = create_engine(settings)
    providers = build_providers(settings)
    for problem in providers.problems:
        print(f"note: {problem}")
    async with create_session_factory(engine)() as s:
        stats = await AnalysisPipeline(s, providers, daily_budget=settings.ai_daily_token_budget).run(
            stage_a_limit=limit, llm_limit=llm_limit
        )
        await s.commit()
    await providers.aclose()
    await engine.dispose()
    if stats.skipped_busy:
        print(
            "Another analysis run is in progress (usually the background worker): nothing done. "
            "Try again in a few minutes, or stop the worker first: docker compose stop worker beat"
        )
        return 3
    print({k: v for k, v in stats.__dict__.items() if k != "errors"}, "errors:", stats.errors[:3])
    return 0


async def reanalyse(
    session: AsyncSession, providers: AIProviders, target: str, *, daily_budget: int | None = None
) -> tuple[list[uuid.UUID], PipelineStats | None]:
    """Forget the AI summary of one item and analyse it again now.

    ``target`` is a CVE id (every copy of it, from every source), an item id (UUID) or a canonical key such
    as ``gh-release:acme/tool:v2.0``. Returns the items found and the run's stats (None when none was found).
    """
    from sqlalchemy import delete, or_, select

    from app.ai.pipeline import AnalysisPipeline
    from app.models import AIAnalysis, Article
    from app.models.enums import AnalysisKind

    target = target.strip()
    if _CVE_RE.match(target):
        where = Article.canonical_key == f"cve:{target.upper()}"
    else:
        try:
            item_id = uuid.UUID(target)
        except ValueError:
            where = Article.canonical_key == target
        else:
            key = await session.scalar(select(Article.canonical_key).where(Article.id == item_id))
            where = or_(Article.id == item_id, Article.canonical_key == key) if key else Article.id == item_id
    ids = list(await session.scalars(select(Article.id).where(where)))
    if not ids:
        return [], None
    await session.execute(
        delete(AIAnalysis).where(AIAnalysis.article_id.in_(ids), AIAnalysis.kind == AnalysisKind.SUMMARY)
    )
    stats = await AnalysisPipeline(session, providers, daily_budget=daily_budget).run(
        article_ids=ids, llm_limit=len(ids)
    )
    return ids, stats


async def _reanalyse(target: str) -> int:
    from app.ai.providers import build_providers

    settings = get_settings()
    engine = create_engine(settings)
    providers = build_providers(settings)
    for problem in providers.problems:
        print(f"note: {problem}")
    try:
        async with create_session_factory(engine)() as s:
            ids, stats = await reanalyse(s, providers, target, daily_budget=settings.ai_daily_token_budget)
            if stats is None:
                print(f"No item found for '{target}' (a CVE id, an item id or a canonical key)")
                return 2
            if stats.skipped_busy:
                await s.rollback()  # keep the current summary
                print(
                    "Another analysis run is in progress (usually the background worker): nothing changed. "
                    "Try again in a few minutes, or stop the worker first: docker compose stop worker beat"
                )
                return 3
            await s.commit()
    finally:
        await providers.aclose()
        await engine.dispose()
    print(f"items found: {len(ids)}  analysed: {stats.analysed}  failed: {stats.analysis_failed}  "
          f"errors: {stats.errors[:1]}")  # fmt: skip
    if providers.llm is None:
        print("note: no AI model is configured, so only the rule-based analysis ran")
    elif stats.skipped_budget:
        print("note: today's AI token budget (AI_DAILY_TOKEN_BUDGET) is used up: try again tomorrow")
    return 1 if stats.analysis_failed else 0


async def _cleanup() -> None:
    """Run the daily retention cleanup now (RETENTION_* settings)."""
    from datetime import UTC, datetime

    from app.services.retention import cleanup

    settings = get_settings()
    engine = create_engine(settings)
    async with create_session_factory(engine)() as s:
        out = await cleanup(s, settings, datetime.now(UTC))
        await s.commit()
    await engine.dispose()
    print(f"deleted: {out.skills_deleted} inactive Skills Radar entries "
          f"(older than {settings.retention_inactive_skills_days} days), "
          f"{out.jobs_deleted} job logs (older than {settings.retention_jobs_days} days)")  # fmt: skip


async def _ai_security_classify() -> None:
    """Classify every pending CVE for the AI API security page now (otherwise done hourly in batches)."""
    from app.ai_security import classify_pending

    engine = create_engine(get_settings())
    total = 0
    async with create_session_factory(engine)() as s:
        while n := await classify_pending(s):
            total += n
    await engine.dispose()
    print(f"classified: {total} vulnerabilities")


def main() -> None:
    parser = argparse.ArgumentParser(prog="app.cli")
    sub = parser.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("create-admin")
    p.add_argument("--email", required=True)
    p.add_argument("--full-name")
    sub.add_parser("sources", help="List data sources and their health")
    p = sub.add_parser("ingest", help="Run one source now (without Celery)")
    p.add_argument("slug")
    sub.add_parser("sync-sources", help="Add catalog sources missing from the database")
    p = sub.add_parser("ai-analyze", help="Run the AI pipeline once")
    p.add_argument("--limit", type=int, default=5000)
    p.add_argument("--llm-limit", type=int, default=20)
    p = sub.add_parser("reanalyse", help="Analyse one item again now (CVE id, item id or canonical key)")
    p.add_argument("target")
    sub.add_parser("cleanup", help="Delete inactive Skills Radar entries and old job logs now")
    sub.add_parser("ai-security-classify", help="Tag pending CVEs with AI components and attack types now")
    args = parser.parse_args()
    if args.cmd == "create-admin":
        raise SystemExit(asyncio.run(_create_admin(args.email, args.full_name)))
    elif args.cmd == "sources":
        asyncio.run(_list_sources())
    elif args.cmd == "ingest":
        raise SystemExit(asyncio.run(_ingest(args.slug)))
    elif args.cmd == "sync-sources":
        asyncio.run(_sync_sources())
    elif args.cmd == "ai-analyze":
        raise SystemExit(asyncio.run(_ai_analyze(args.limit, args.llm_limit)))
    elif args.cmd == "cleanup":
        asyncio.run(_cleanup())
    elif args.cmd == "ai-security-classify":
        asyncio.run(_ai_security_classify())
    elif args.cmd == "reanalyse":
        raise SystemExit(asyncio.run(_reanalyse(args.target)))


if __name__ == "__main__":
    main()
