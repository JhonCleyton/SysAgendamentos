"""add payment motorista registration fields

Revision ID: d4b8e1f23a01
Revises: c3a7f9d12e01
Create Date: 2026-04-26 13:10:00.000000

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'd4b8e1f23a01'
down_revision = 'c3a7f9d12e01'
branch_labels = None
depends_on = None


def upgrade():
    conn = op.get_bind()
    inspector = sa.inspect(conn)
    columns = [c['name'] for c in inspector.get_columns('payments')]

    with op.batch_alter_table('payments') as batch_op:
        if 'registrado_por_motorista' not in columns:
            batch_op.add_column(sa.Column('registrado_por_motorista', sa.Boolean(), server_default='0'))
        if 'motorista_registrou_id' not in columns:
            batch_op.add_column(sa.Column('motorista_registrou_id', sa.Integer(), nullable=True))


def downgrade():
    with op.batch_alter_table('payments') as batch_op:
        batch_op.drop_column('motorista_registrou_id')
        batch_op.drop_column('registrado_por_motorista')
