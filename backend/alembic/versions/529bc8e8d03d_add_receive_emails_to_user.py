"""Add receive_emails to User

Revision ID: 529bc8e8d03d
Revises:
Create Date: 2026-11-21 16:41:14.489237

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '529bc8e8d03d'
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # existing rows in users need a value, so add a temporary server_default
    op.add_column(
        'users',
        sa.Column(
            'receive_emails',
            sa.Boolean(),
            nullable=False,
            server_default=sa.text('true'),
        ),
    )
    # optional: drop the DB-level default so only the app sets it
    # op.alter_column('users', 'receive_emails', server_default=None)


def downgrade() -> None:
    op.drop_column('users', 'receive_emails')