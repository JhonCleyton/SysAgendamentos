from datetime import datetime, timedelta
from app import db


class DriverProfile(db.Model):
    """Perfil estendido do motorista (1:1 com User onde role='motorista')."""
    __tablename__ = 'driver_profiles'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), unique=True, nullable=False)

    # Documentos
    cnh_numero = db.Column(db.String(20), nullable=True)
    cnh_categoria = db.Column(db.String(5), nullable=True)  # B, C, D, E
    cnh_validade = db.Column(db.Date, nullable=True)
    cnh_foto = db.Column(db.String(255), nullable=True)

    # Veículo
    veiculo_marca = db.Column(db.String(50), nullable=True)
    veiculo_modelo = db.Column(db.String(50), nullable=True)
    veiculo_ano = db.Column(db.Integer, nullable=True)
    veiculo_cor = db.Column(db.String(30), nullable=True)
    veiculo_placa = db.Column(db.String(10), nullable=True)
    veiculo_foto = db.Column(db.String(255), nullable=True)

    # Bio / Apresentação
    bio = db.Column(db.Text, nullable=True)
    experiencia_anos = db.Column(db.Integer, default=0)
    idiomas_falados = db.Column(db.String(100), nullable=True)  # "pt,en,es"

    # Avaliação média (cache)
    avaliacao_media = db.Column(db.Float, default=5.0)
    total_corridas = db.Column(db.Integer, default=0)

    # Status
    disponivel = db.Column(db.Boolean, default=True)  # online/offline manual
    aceita_freelancer = db.Column(db.Boolean, default=False)  # aceita ser freelancer premium

    # Localização em tempo real
    lat_atual = db.Column(db.Float, nullable=True)
    lng_atual = db.Column(db.Float, nullable=True)
    ultima_posicao_em = db.Column(db.DateTime, nullable=True)

    # Timestamps
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relacionamentos
    user = db.relationship('User', backref=db.backref('driver_profile', uselist=False, lazy='joined'))
    disponibilidades = db.relationship('DriverAvailability', backref='motorista', lazy='dynamic',
                                        cascade='all, delete-orphan')

    @property
    def nome(self):
        return self.user.nome if self.user else ''

    @property
    def foto_perfil(self):
        return self.user.foto_perfil if self.user else None

    @property
    def cnh_valida(self):
        if not self.cnh_validade:
            return False
        return self.cnh_validade >= datetime.utcnow().date()

    @property
    def perfil_completo(self):
        """Verifica se o motorista preencheu dados mínimos."""
        return all([
            self.cnh_numero,
            self.veiculo_placa,
            self.user.foto_perfil,
        ])

    def esta_disponivel_em(self, data_hora, duracao_min=60):
        """Verifica se o motorista está disponível em determinado horário."""
        if not self.disponivel:
            return False

        dia_semana = data_hora.weekday()  # 0=Monday
        hora = data_hora.time()
        fim_estimado = (data_hora + timedelta(minutes=duracao_min)).time()

        # Verificar se tem disponibilidade cadastrada para esse dia/hora
        for disp in self.disponibilidades.filter_by(dia_semana=dia_semana, ativo=True).all():
            if disp.hora_inicio <= hora and disp.hora_fim >= fim_estimado:
                return True

        return False

    def tem_conflito(self, data_hora, duracao_min=60):
        """Verifica se já tem corrida agendada no horário.
        Considera a duração de cada corrida existente + margem de retorno."""
        from app.models.ride import Ride
        inicio_nova = data_hora
        fim_nova = data_hora + timedelta(minutes=duracao_min)

        corridas_existentes = Ride.query.filter(
            Ride.motorista_id == self.user_id,
            Ride.status.in_(['agendado', 'confirmado', 'em_andamento']),
            Ride.agendada_para.isnot(None),
        ).filter(
            db.or_(
                Ride.concluida_em.is_(None),
                Ride.concluida_em > inicio_nova
            )
        ).all()

        for corrida in corridas_existentes:
            # Duração da corrida existente + 60min buffer de retorno
            dur_existente = (corrida.duracao_min or 60) + 60
            if corrida.tour_horas:
                dur_existente = int(corrida.tour_horas * 60) + 60
            inicio_existente = corrida.agendada_para
            fim_existente = inicio_existente + timedelta(minutes=dur_existente)

            # Verifica sobreposição
            if inicio_nova < fim_existente and fim_nova > inicio_existente:
                return True

        return False

    def to_dict(self):
        return {
            'id': self.id,
            'user_id': self.user_id,
            'nome': self.nome,
            'foto_perfil': self.foto_perfil,
            'bio': self.bio,
            'experiencia_anos': self.experiencia_anos,
            'avaliacao_media': self.avaliacao_media,
            'total_corridas': self.total_corridas,
            'disponivel': self.disponivel,
            'veiculo': f'{self.veiculo_marca} {self.veiculo_modelo} ({self.veiculo_cor})' if self.veiculo_marca else None,
            'veiculo_placa': self.veiculo_placa,
        }

    def __repr__(self):
        return f'<DriverProfile user_id={self.user_id}>'


class DriverAvailability(db.Model):
    """Horários de disponibilidade recorrentes do motorista."""
    __tablename__ = 'driver_availabilities'

    id = db.Column(db.Integer, primary_key=True)
    driver_profile_id = db.Column(db.Integer, db.ForeignKey('driver_profiles.id'), nullable=False)

    # Dia da semana: 0=Segunda, 1=Terça, ..., 6=Domingo
    dia_semana = db.Column(db.Integer, nullable=False)
    hora_inicio = db.Column(db.Time, nullable=False)
    hora_fim = db.Column(db.Time, nullable=False)

    ativo = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    DIAS_SEMANA = {
        0: 'Segunda-feira',
        1: 'Terça-feira',
        2: 'Quarta-feira',
        3: 'Quinta-feira',
        4: 'Sexta-feira',
        5: 'Sábado',
        6: 'Domingo',
    }

    @property
    def dia_label(self):
        return self.DIAS_SEMANA.get(self.dia_semana, '')

    def __repr__(self):
        return f'<DriverAvailability {self.dia_label} {self.hora_inicio}-{self.hora_fim}>'
