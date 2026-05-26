"""add driver profile, availability and ride driver fields

Revision ID: c3a7f9d12e01
Revises: 1d660895249e
Create Date: 2026-04-26 12:00:00.000000

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'c3a7f9d12e01'
down_revision = ('1d660895249e', 'a078dd82f130')
branch_labels = None
depends_on = None


def _table_exists(conn, name):
    result = conn.execute(
        sa.text("SELECT name FROM sqlite_master WHERE type='table' AND name=:n"),
        {'n': name}
    )
    return result.fetchone() is not None


def upgrade():
    conn = op.get_bind()

    # Driver Profiles
    if not _table_exists(conn, 'driver_profiles'):
        op.create_table('driver_profiles',
            sa.Column('id', sa.Integer(), nullable=False),
            sa.Column('user_id', sa.Integer(), nullable=False),
            sa.Column('cnh_numero', sa.String(length=20), nullable=True),
            sa.Column('cnh_categoria', sa.String(length=5), nullable=True),
            sa.Column('cnh_validade', sa.Date(), nullable=True),
            sa.Column('cnh_foto', sa.String(length=255), nullable=True),
            sa.Column('veiculo_marca', sa.String(length=50), nullable=True),
            sa.Column('veiculo_modelo', sa.String(length=50), nullable=True),
            sa.Column('veiculo_ano', sa.Integer(), nullable=True),
            sa.Column('veiculo_cor', sa.String(length=30), nullable=True),
            sa.Column('veiculo_placa', sa.String(length=10), nullable=True),
            sa.Column('veiculo_foto', sa.String(length=255), nullable=True),
            sa.Column('bio', sa.Text(), nullable=True),
            sa.Column('experiencia_anos', sa.Integer(), server_default='0'),
            sa.Column('idiomas_falados', sa.String(length=100), nullable=True),
            sa.Column('avaliacao_media', sa.Float(), server_default='5.0'),
            sa.Column('total_corridas', sa.Integer(), server_default='0'),
            sa.Column('disponivel', sa.Boolean(), server_default='1'),
            sa.Column('aceita_freelancer', sa.Boolean(), server_default='0'),
            sa.Column('lat_atual', sa.Float(), nullable=True),
            sa.Column('lng_atual', sa.Float(), nullable=True),
            sa.Column('ultima_posicao_em', sa.DateTime(), nullable=True),
            sa.Column('created_at', sa.DateTime(), nullable=True),
            sa.Column('updated_at', sa.DateTime(), nullable=True),
            sa.ForeignKeyConstraint(['user_id'], ['users.id'], ),
            sa.PrimaryKeyConstraint('id'),
            sa.UniqueConstraint('user_id')
        )

    # Driver Availabilities
    if not _table_exists(conn, 'driver_availabilities'):
        op.create_table('driver_availabilities',
            sa.Column('id', sa.Integer(), nullable=False),
            sa.Column('driver_profile_id', sa.Integer(), nullable=False),
            sa.Column('dia_semana', sa.Integer(), nullable=False),
            sa.Column('hora_inicio', sa.Time(), nullable=False),
            sa.Column('hora_fim', sa.Time(), nullable=False),
            sa.Column('ativo', sa.Boolean(), server_default='1'),
            sa.Column('created_at', sa.DateTime(), nullable=True),
            sa.ForeignKeyConstraint(['driver_profile_id'], ['driver_profiles.id'], ),
            sa.PrimaryKeyConstraint('id')
        )

    # Ride driver fields — use individual add_column (SQLite friendly)
    ride_columns = [
        sa.Column('motorista_id', sa.Integer(), nullable=True),
        sa.Column('aceito_em', sa.DateTime(), nullable=True),
        sa.Column('rejeitado_em', sa.DateTime(), nullable=True),
        sa.Column('motivo_rejeicao', sa.String(length=300), nullable=True),
        sa.Column('prazo_aceite', sa.DateTime(), nullable=True),
        sa.Column('freelancer', sa.Boolean(), server_default='0'),
        sa.Column('iniciada_pelo_motorista_em', sa.DateTime(), nullable=True),
        sa.Column('finalizada_pelo_motorista_em', sa.DateTime(), nullable=True),
        sa.Column('cliente_confirmou_fim', sa.Boolean(), server_default='0'),
        sa.Column('cliente_confirmou_fim_em', sa.DateTime(), nullable=True),
        sa.Column('tour_horas', sa.Float(), nullable=True),
        sa.Column('tour_inicio_real', sa.DateTime(), nullable=True),
        sa.Column('tour_fim_real', sa.DateTime(), nullable=True),
        sa.Column('link_familiar_token', sa.String(length=64), nullable=True),
        sa.Column('link_familiar_expira_em', sa.DateTime(), nullable=True),
        sa.Column('link_familiar_telefone', sa.String(length=20), nullable=True),
    ]

    # Get existing column names to skip duplicates
    result = conn.execute(sa.text("PRAGMA table_info('rides')"))
    existing = {row[1] for row in result}

    for col in ride_columns:
        if col.name not in existing:
            op.add_column('rides', col)


def downgrade():
    cols_to_drop = [
        'link_familiar_telefone', 'link_familiar_expira_em', 'link_familiar_token',
        'tour_fim_real', 'tour_inicio_real', 'tour_horas',
        'cliente_confirmou_fim_em', 'cliente_confirmou_fim',
        'finalizada_pelo_motorista_em', 'iniciada_pelo_motorista_em',
        'freelancer', 'prazo_aceite', 'motivo_rejeicao', 'rejeitado_em',
        'aceito_em', 'motorista_id',
    ]
    for col in cols_to_drop:
        try:
            op.drop_column('rides', col)
        except Exception:
            pass

    op.drop_table('driver_availabilities')
    op.drop_table('driver_profiles')
