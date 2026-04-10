"""add action rollback reference

Revision ID: c21e6b4c9a11
Revises: b8e1c2d4f901
Create Date: 2026-04-10 16:20:00.000000

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "c21e6b4c9a11"
down_revision: Union[str, Sequence[str], None] = "b8e1c2d4f901"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)

    columns = {column["name"] for column in inspector.get_columns("actions")}
    if "rollback_of_action_id" not in columns:
        op.add_column("actions", sa.Column("rollback_of_action_id", sa.Integer(), nullable=True))

    indexes = {index["name"] for index in inspector.get_indexes("actions")}
    rollback_index = op.f("ix_actions_rollback_of_action_id")
    if rollback_index not in indexes:
        op.create_index(rollback_index, "actions", ["rollback_of_action_id"], unique=False)

    if bind.dialect.name != "sqlite":
        op.create_foreign_key(
            "fk_actions_rollback_of_action_id_actions",
            "actions",
            "actions",
            ["rollback_of_action_id"],
            ["id"],
            ondelete="SET NULL",
        )


def downgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)

    if bind.dialect.name != "sqlite":
        op.drop_constraint("fk_actions_rollback_of_action_id_actions", "actions", type_="foreignkey")

    indexes = {index["name"] for index in inspector.get_indexes("actions")}
    rollback_index = op.f("ix_actions_rollback_of_action_id")
    if rollback_index in indexes:
        op.drop_index(rollback_index, table_name="actions")

    columns = {column["name"] for column in inspector.get_columns("actions")}
    if "rollback_of_action_id" in columns:
        op.drop_column("actions", "rollback_of_action_id")
