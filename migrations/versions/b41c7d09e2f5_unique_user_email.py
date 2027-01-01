"""unique user email, ignoring case

Revision ID: b41c7d09e2f5
Revises: 7e8d65232bda
Create Date: 2026-12-28 15:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'b41c7d09e2f5'
down_revision: Union[str, Sequence[str], None] = '7e8d65232bda'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_index('uq_users_email_lower', 'users', [sa.text('lower(email)')], unique=True)


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_index('uq_users_email_lower', table_name='users')
