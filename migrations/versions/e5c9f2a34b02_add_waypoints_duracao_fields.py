"""add waypoints and duracao_min fields to rides

Revision ID: e5c9f2a34b02
Revises: d4b8e1f23a01
Create Date: 2026-04-27 08:00:00.000000

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'e5c9f2a34b02'
down_revision = 'd4b8e1f23a01'
branch_labels = None
depends_on = None


def upgrade():
    conn = op.get_bind()

    # Get existing column names
    result = conn.execute(sa.text("PRAGMA table_info('rides')"))
    existing = {row[1] for row in result}

    columns_to_add = [
        ('waypoints', sa.Column('waypoints', sa.Text(), nullable=True)),
        ('duracao_min', sa.Column('duracao_min', sa.Integer(), nullable=True)),
    ]

    for col_name, col in columns_to_add:
        if col_name not in existing:
            op.add_column('rides', col)


def downgrade():
    for col in ['duracao_min', 'waypoints']:
        try:
            op.drop_column('rides', col)
        except Exception:
            pass
