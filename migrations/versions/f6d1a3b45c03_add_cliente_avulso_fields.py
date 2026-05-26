"""add cliente_nome_avulso and cliente_telefone_avulso fields to rides

Revision ID: f6d1a3b45c03
Revises: e5c9f2a34b02
Create Date: 2026-04-27 09:00:00.000000

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'f6d1a3b45c03'
down_revision = 'e5c9f2a34b02'
branch_labels = None
depends_on = None


def upgrade():
    conn = op.get_bind()

    result = conn.execute(sa.text("PRAGMA table_info('rides')"))
    existing = {row[1] for row in result}

    columns_to_add = [
        ('cliente_nome_avulso', sa.Column('cliente_nome_avulso', sa.String(200), nullable=True)),
        ('cliente_telefone_avulso', sa.Column('cliente_telefone_avulso', sa.String(30), nullable=True)),
    ]

    for col_name, col in columns_to_add:
        if col_name not in existing:
            op.add_column('rides', col)


def downgrade():
    for col in ['cliente_telefone_avulso', 'cliente_nome_avulso']:
        try:
            op.drop_column('rides', col)
        except Exception:
            pass
