"""Add rows_used_total to user_usage

Revision ID: a1b2c3d4e5f6
Revises: 7556786e87f8
Create Date: 2026-04-09 00:00:00.000000

"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = 'a1b2c3d4e5f6'
down_revision: Union[str, None] = '7556786e87f8'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        'user_usage',
        sa.Column('rows_used_total', sa.Integer(), nullable=False, server_default='0')
    )


def downgrade() -> None:
    op.drop_column('user_usage', 'rows_used_total')
