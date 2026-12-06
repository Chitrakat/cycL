"""Make the legacy generated-workout FTP column optional.

Revision ID: 002
Revises: 001
"""

from alembic import op
import sqlalchemy as sa


revision = "002"
down_revision = "001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table("generated_workouts") as batch:
        batch.alter_column("ftp", existing_type=sa.Integer(), nullable=True)


def downgrade() -> None:
    op.execute("UPDATE generated_workouts SET ftp = 0 WHERE ftp IS NULL")
    with op.batch_alter_table("generated_workouts") as batch:
        batch.alter_column("ftp", existing_type=sa.Integer(), nullable=False)
