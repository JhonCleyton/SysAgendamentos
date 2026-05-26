"""add fixed_routes table

Revision ID: a7b8c9d0e1f2
Revises: 1d660895249e
Create Date: 2026-04-28 17:00:00.000000

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'a7b8c9d0e1f2'
down_revision = 'f6d1a3b45c03'
branch_labels = None
depends_on = None


def upgrade():
    conn = op.get_bind()
    inspector = sa.inspect(conn)
    existing_tables = inspector.get_table_names()

    if 'fixed_routes' not in existing_tables:
        op.create_table('fixed_routes',
            sa.Column('id', sa.Integer(), nullable=False),
            sa.Column('origem', sa.String(length=200), nullable=False),
            sa.Column('destino', sa.String(length=200), nullable=False),
            sa.Column('valor', sa.Float(), nullable=False),
            sa.Column('ativo', sa.Boolean(), nullable=False, server_default='1'),
            sa.Column('ordem', sa.Integer(), nullable=False, server_default='0'),
            sa.PrimaryKeyConstraint('id')
        )


def downgrade():
    op.drop_table('fixed_routes')
