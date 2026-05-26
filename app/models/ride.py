from datetime import datetime
import secrets
from app import db


class Ride(db.Model):
    __tablename__ = 'rides'

    id = db.Column(db.Integer, primary_key=True)
    codigo = db.Column(db.String(12), unique=True, nullable=False, index=True)

    # Tipo: urbano | viagem | turistico
    tipo = db.Column(db.String(20), nullable=False, default='urbano')

    # Partes envolvidas
    cliente_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)
    motorista_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)

    # Cliente não cadastrado (corrida avulsa — acertada pessoalmente)
    cliente_nome_avulso = db.Column(db.String(200), nullable=True)
    cliente_telefone_avulso = db.Column(db.String(30), nullable=True)

    # Aceite do motorista
    aceito_em = db.Column(db.DateTime, nullable=True)
    rejeitado_em = db.Column(db.DateTime, nullable=True)
    motivo_rejeicao = db.Column(db.String(300), nullable=True)
    prazo_aceite = db.Column(db.DateTime, nullable=True)  # deadline para aceitar/rejeitar
    freelancer = db.Column(db.Boolean, default=False)  # corrida redirecionada para freelancer

    # Fluxo da corrida (motorista)
    iniciada_pelo_motorista_em = db.Column(db.DateTime, nullable=True)
    finalizada_pelo_motorista_em = db.Column(db.DateTime, nullable=True)
    cliente_confirmou_fim = db.Column(db.Boolean, default=False)
    cliente_confirmou_fim_em = db.Column(db.DateTime, nullable=True)

    # Tour por horas
    tour_horas = db.Column(db.Float, nullable=True)  # se != None, é tour com duração em horas
    tour_inicio_real = db.Column(db.DateTime, nullable=True)
    tour_fim_real = db.Column(db.DateTime, nullable=True)

    # Link rastreamento para familiar
    link_familiar_token = db.Column(db.String(64), unique=True, nullable=True)
    link_familiar_expira_em = db.Column(db.DateTime, nullable=True)
    link_familiar_telefone = db.Column(db.String(20), nullable=True)

    # Origem / Destino
    origem_endereco = db.Column(db.String(300), nullable=False)
    origem_lat = db.Column(db.Float, nullable=True)
    origem_lng = db.Column(db.Float, nullable=True)
    destino_endereco = db.Column(db.String(300), nullable=False)
    destino_lat = db.Column(db.Float, nullable=True)
    destino_lng = db.Column(db.Float, nullable=True)

    # Waypoints (JSON serializado)
    waypoints = db.Column(db.Text, nullable=True)

    # Agendamento
    agendada_para = db.Column(db.DateTime, nullable=True)
    observacoes = db.Column(db.Text, nullable=True)
    passageiros = db.Column(db.Integer, default=1)

    # Distância e tempo
    distancia_km = db.Column(db.Float, nullable=True)
    duracao_min = db.Column(db.Integer, nullable=True)

    # Veículo
    veiculo_tipo_id = db.Column(db.Integer, db.ForeignKey('vehicle_types.id'), nullable=True)
    veiculo_tipo = db.relationship('VehicleType', backref='corridas', lazy='joined')

    # Financeiro
    valor_total = db.Column(db.Float, nullable=False, default=0.0)
    valor_entrada = db.Column(db.Float, nullable=True)
    desconto = db.Column(db.Float, default=0.0)

    # Status: agendado | confirmado | em_andamento | concluido | cancelado
    status = db.Column(db.String(20), nullable=False, default='agendado', index=True)
    motivo_cancelamento = db.Column(db.String(300), nullable=True)

    # Tracking ao vivo
    token_tracking = db.Column(db.String(64), unique=True, nullable=True)
    lat_atual = db.Column(db.Float, nullable=True)
    lng_atual = db.Column(db.Float, nullable=True)
    velocidade_atual = db.Column(db.Float, nullable=True)
    ultima_atualizacao_gps = db.Column(db.DateTime, nullable=True)

    # Avaliação
    avaliacao = db.Column(db.Integer, nullable=True)  # 1-5
    comentario = db.Column(db.Text, nullable=True)
    avaliacao_solicitada = db.Column(db.Boolean, default=False)

    # Controle de lembretes WhatsApp
    lembrete_24h_enviado = db.Column(db.Boolean, default=False)
    lembrete_2h_enviado = db.Column(db.Boolean, default=False)

    # Cancelamento
    cancelado_em = db.Column(db.DateTime, nullable=True)
    cancelado_por = db.Column(db.String(20), nullable=True)  # 'cliente' | 'admin'
    multa_retida = db.Column(db.Float, nullable=True)

    # Timestamps
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    iniciada_em = db.Column(db.DateTime, nullable=True)
    concluida_em = db.Column(db.DateTime, nullable=True)

    # Relacionamentos
    pagamentos = db.relationship('Payment', backref='corrida', lazy='dynamic')
    motorista = db.relationship('User', foreign_keys=[motorista_id], backref='corridas_motorista', lazy='joined')

    STATUS_LABELS = {
        'aguardando_pagamento': ('Aguardando Pagamento', 'warning'),
        'agendado': ('Agendado', 'secondary'),
        'confirmado': ('Confirmado', 'info'),
        'em_andamento': ('Em Andamento', 'primary'),
        'concluido': ('Concluído', 'success'),
        'cancelado': ('Cancelado', 'danger'),
    }

    TIPO_LABELS = {
        'urbano': 'Corrida Urbana',
        'viagem': 'Viagem',
        'turistico': 'Passeio Turístico',
    }

    def gerar_codigo(self):
        self.codigo = secrets.token_hex(6).upper()

    def gerar_token_tracking(self):
        self.token_tracking = secrets.token_urlsafe(32)
        return self.token_tracking

    def gerar_link_familiar(self):
        """Gera token único para link de rastreamento familiar."""
        self.link_familiar_token = secrets.token_urlsafe(32)
        return self.link_familiar_token

    @property
    def pode_aceitar(self):
        """Motorista pode aceitar se está agendado e dentro do prazo."""
        if self.status != 'agendado' or self.aceito_em or self.rejeitado_em:
            return False
        if self.prazo_aceite and datetime.utcnow() > self.prazo_aceite:
            return False
        return True

    @property
    def pode_rejeitar(self):
        """Motorista pode rejeitar se está agendado e dentro do prazo."""
        if self.status not in ('agendado', 'confirmado'):
            return False
        if self.rejeitado_em:
            return False
        # Não pode rejeitar se falta menos de 24h
        if self.agendada_para:
            from datetime import timedelta
            if (self.agendada_para - datetime.utcnow()).total_seconds() < 24 * 3600:
                return False
        return True

    @property
    def pode_iniciar(self):
        """Motorista pode iniciar se confirmado e não iniciado."""
        return self.status == 'confirmado' and not self.iniciada_pelo_motorista_em

    @property
    def pode_finalizar(self):
        """Motorista pode finalizar se em andamento."""
        return self.status == 'em_andamento' and self.iniciada_pelo_motorista_em and not self.finalizada_pelo_motorista_em

    @property
    def status_label(self):
        return self.STATUS_LABELS.get(self.status, (self.status, 'secondary'))

    @property
    def tipo_label(self):
        return self.TIPO_LABELS.get(self.tipo, self.tipo)

    @property
    def valor_saldo(self):
        total_pago = sum(p.valor for p in self.pagamentos if p.status == 'aprovado')
        return max(0, self.valor_total - total_pago)

    @property
    def totalmente_pago(self):
        return self.valor_saldo <= 0

    @property
    def pagamento_confirmado_em(self):
        """Datetime do primeiro pagamento aprovado."""
        aprovados = self.pagamentos.filter_by(status='aprovado').order_by('created_at').all()
        return aprovados[0].created_at if aprovados else None

    def pode_cancelar_sem_multa(self, grace_hours=2):
        """True se dentro do prazo de arrependimento ou ainda não pago."""
        pago_em = self.pagamento_confirmado_em
        if not pago_em:
            return True
        from datetime import timedelta
        return (datetime.utcnow() - pago_em).total_seconds() <= grace_hours * 3600

    def calcular_multa(self, proximity_hours=4):
        """Valor a reter. Retorna sinal (entrada) normalmente;
        retorna valor total se cancelamento próximo do horário."""
        if not self.pagamento_confirmado_em:
            return 0.0
        multa_base = self.valor_entrada or 0.0
        if self.agendada_para:
            segundos = (self.agendada_para - datetime.utcnow()).total_seconds()
            if 0 < segundos <= proximity_hours * 3600:
                return round(self.valor_total, 2)
        return round(multa_base, 2)

    def to_dict(self):
        return {
            'id': self.id,
            'codigo': self.codigo,
            'tipo': self.tipo,
            'origem_endereco': self.origem_endereco,
            'destino_endereco': self.destino_endereco,
            'agendada_para': self.agendada_para.isoformat() if self.agendada_para else None,
            'valor_total': self.valor_total,
            'status': self.status,
            'lat_atual': self.lat_atual,
            'lng_atual': self.lng_atual,
            'velocidade_atual': self.velocidade_atual,
        }

    def __repr__(self):
        return f'<Ride {self.codigo} [{self.status}]>'
