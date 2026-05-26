import random
import string
from datetime import datetime
from app import db


class Ticket(db.Model):
    __tablename__ = 'tickets'

    id = db.Column(db.Integer, primary_key=True)
    codigo = db.Column(db.String(20), unique=True, nullable=False, index=True)

    cliente_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    ride_id = db.Column(db.Integer, db.ForeignKey('rides.id'), nullable=True)

    assunto = db.Column(db.String(200), nullable=False)
    categoria = db.Column(db.String(50), default='outro')
    status = db.Column(db.String(30), default='aberto', index=True)
    prioridade = db.Column(db.String(20), default='normal')

    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    cliente = db.relationship('User', foreign_keys=[cliente_id], backref='tickets', lazy='joined')
    ride = db.relationship('Ride', backref='tickets', lazy='joined')
    mensagens = db.relationship('TicketMessage', backref='ticket', lazy='dynamic',
                                order_by='TicketMessage.created_at')

    CATEGORIAS = {
        'cancelamento': 'Cancelamento / Reembolso',
        'reagendamento': 'Reagendamento',
        'reclamacao': 'Reclamação',
        'elogio': 'Elogio',
        'duvida': 'Dúvida',
        'outro': 'Outro',
    }

    STATUS_LABELS = {
        'aberto': ('Aberto', 'warning'),
        'em_andamento': ('Em andamento', 'info'),
        'aguardando_cliente': ('Aguardando você', 'primary'),
        'resolvido': ('Resolvido', 'success'),
        'fechado': ('Fechado', 'secondary'),
    }

    PRIORIDADE_LABELS = {
        'baixa': ('Baixa', 'secondary'),
        'normal': ('Normal', 'info'),
        'alta': ('Alta', 'warning'),
        'urgente': ('Urgente', 'danger'),
    }

    def gerar_codigo(self):
        while True:
            codigo = 'TK' + ''.join(random.choices(string.digits, k=6))
            if not Ticket.query.filter_by(codigo=codigo).first():
                self.codigo = codigo
                break

    @property
    def categoria_label(self):
        return self.CATEGORIAS.get(self.categoria, self.categoria)

    @property
    def status_label(self):
        return self.STATUS_LABELS.get(self.status, (self.status, 'secondary'))

    @property
    def prioridade_label(self):
        return self.PRIORIDADE_LABELS.get(self.prioridade, (self.prioridade, 'secondary'))

    @property
    def mensagens_nao_lidas_cliente(self):
        return self.mensagens.filter_by(is_admin=True, lido=False).count()

    @property
    def mensagens_nao_lidas_admin(self):
        return self.mensagens.filter_by(is_admin=False, lido=False).count()

    def __repr__(self):
        return f'<Ticket {self.codigo} [{self.status}]>'


class TicketMessage(db.Model):
    __tablename__ = 'ticket_messages'

    id = db.Column(db.Integer, primary_key=True)
    ticket_id = db.Column(db.Integer, db.ForeignKey('tickets.id'), nullable=False)
    autor_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    mensagem = db.Column(db.Text, nullable=False)
    is_admin = db.Column(db.Boolean, default=False)
    lido = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    autor = db.relationship('User', lazy='joined')

    def __repr__(self):
        return f'<TicketMessage ticket={self.ticket_id} admin={self.is_admin}>'
