"""ai api security: AI components and attack types on collected CVEs

Revision ID: 0011
Revises: 0010
Create Date: 2026-11-30 10:00:00
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0011"
down_revision: str | None = "0010"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

T = "security_vulnerabilities"


def upgrade() -> None:
    # Filled by the hourly classification task (aipulse.ai_security_classify) and on every collection.
    op.add_column(
        T, sa.Column("ai_components", postgresql.ARRAY(sa.String(32)), server_default="{}", nullable=False)
    )
    op.add_column(
        T, sa.Column("ai_attack_types", postgresql.ARRAY(sa.String(32)), server_default="{}", nullable=False)
    )
    op.add_column(T, sa.Column("ai_match", postgresql.JSONB(astext_type=sa.Text()), nullable=True))
    op.add_column(T, sa.Column("ai_class_version", sa.SmallInteger(), nullable=True))
    op.create_index("ix_security_vulnerabilities_ai_components", T, ["ai_components"], postgresql_using="gin")
    op.create_index("ix_security_vulnerabilities_ai_class_version", T, ["ai_class_version"])


def downgrade() -> None:
    op.drop_index("ix_security_vulnerabilities_ai_class_version", table_name=T)
    op.drop_index("ix_security_vulnerabilities_ai_components", table_name=T)
    op.drop_column(T, "ai_class_version")
    op.drop_column(T, "ai_match")
    op.drop_column(T, "ai_attack_types")
    op.drop_column(T, "ai_components")
