"""add exibir_valor to services

Revision ID: b8c9d0e1f2a3
Revises: a7b8c9d0e1f2
Create Date: 2026-04-29 10:15:00.000000

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'b8c9d0e1f2a3'
down_revision = 'a7b8c9d0e1f2'
branch_labels = None
depends_on = None


def upgrade():
    conn = op.get_bind()
    inspector = sa.inspect(conn)
    existing_cols = [c['name'] for c in inspector.get_columns('services')]
    if 'exibir_valor' not in existing_cols:
        op.add_column('services', sa.Column('exibir_valor', sa.Boolean(), nullable=False, server_default='1'))


def downgrade():
    op.drop_column('services', 'exibir_valor')
