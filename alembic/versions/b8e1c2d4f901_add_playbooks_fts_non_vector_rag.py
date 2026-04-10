"""add playbooks fts non vector rag

Revision ID: b8e1c2d4f901
Revises: 3f8743d8c0d8
Create Date: 2026-04-10 16:05:00.000000

"""

from typing import Sequence, Union

from alembic import op


# revision identifiers, used by Alembic.
revision: str = "b8e1c2d4f901"
down_revision: Union[str, Sequence[str], None] = "3f8743d8c0d8"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    bind = op.get_bind()
    if bind.dialect.name != "sqlite":
        return

    op.execute(
        """
        CREATE VIRTUAL TABLE IF NOT EXISTS playbooks_fts
        USING fts5(
            name,
            category,
            language,
            trigger_condition,
            remediation_steps,
            content='playbooks',
            content_rowid='id'
        )
        """
    )

    op.execute(
        """
        INSERT INTO playbooks_fts(rowid, name, category, language, trigger_condition, remediation_steps)
        SELECT id, name, category, language, trigger_condition, remediation_steps
        FROM playbooks
        """
    )

    op.execute(
        """
        CREATE TRIGGER IF NOT EXISTS playbooks_ai AFTER INSERT ON playbooks BEGIN
          INSERT INTO playbooks_fts(rowid, name, category, language, trigger_condition, remediation_steps)
          VALUES (new.id, new.name, new.category, new.language, new.trigger_condition, new.remediation_steps);
        END;
        """
    )
    op.execute(
        """
        CREATE TRIGGER IF NOT EXISTS playbooks_ad AFTER DELETE ON playbooks BEGIN
          INSERT INTO playbooks_fts(playbooks_fts, rowid, name, category, language, trigger_condition, remediation_steps)
          VALUES ('delete', old.id, old.name, old.category, old.language, old.trigger_condition, old.remediation_steps);
        END;
        """
    )
    op.execute(
        """
        CREATE TRIGGER IF NOT EXISTS playbooks_au AFTER UPDATE ON playbooks BEGIN
          INSERT INTO playbooks_fts(playbooks_fts, rowid, name, category, language, trigger_condition, remediation_steps)
          VALUES ('delete', old.id, old.name, old.category, old.language, old.trigger_condition, old.remediation_steps);
          INSERT INTO playbooks_fts(rowid, name, category, language, trigger_condition, remediation_steps)
          VALUES (new.id, new.name, new.category, new.language, new.trigger_condition, new.remediation_steps);
        END;
        """
    )


def downgrade() -> None:
    bind = op.get_bind()
    if bind.dialect.name != "sqlite":
        return

    op.execute("DROP TRIGGER IF EXISTS playbooks_au")
    op.execute("DROP TRIGGER IF EXISTS playbooks_ad")
    op.execute("DROP TRIGGER IF EXISTS playbooks_ai")
    op.execute("DROP TABLE IF EXISTS playbooks_fts")
