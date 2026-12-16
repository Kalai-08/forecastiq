"""merge products_sales and audit_logs

Revision ID: 1aaf0821d8d3
Revises: 9edd72b8fda3, c3a91f5e2b44
Create Date: 2026-12-16 18:13:44.355408

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '1aaf0821d8d3'
down_revision: Union[str, Sequence[str], None] = ('9edd72b8fda3', 'c3a91f5e2b44')
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    pass


def downgrade() -> None:
    """Downgrade schema."""
    pass
