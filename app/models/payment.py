from datetime import datetime
import secrets
from app import db


class Payment(db.Model):
    __tablename__ = 'payments'

    id = db.Column(db.Integer, primary_key=True)
    codigo = db.Column(db.String(20), unique=True, nullable=False, index=True)

    # Relacionamentos
    ride_id = db.Column(db.Integer, db.ForeignKey('rides.id'), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)

    # Tipo: entrada | saldo | total
    tipo = db.Column(db.String(20), nullable=False, default='total')

    # Método: pix | cartao_credito | cartao_debito | dinheiro | transferencia
    metodo = db.Column(db.String(30), nullable=False, default='pix')

    # Valores
    valor = db.Column(db.Float, nullable=False)
    valor_desconto = db.Column(db.Float, default=0.0)
    taxa_processamento = db.Column(db.Float, default=0.0)

    # Status: pendente | aguardando | aprovado | recusado | estornado | cancelado
    status = db.Column(db.String(20), nullable=False, default='pendente', index=True)
    motivo_recusa = db.Column(db.String(300), nullable=True)

    # Gateway (Stripe)
    stripe_payment_intent = db.Column(db.String(100), nullable=True)
    stripe_charge_id = db.Column(db.String(100), nullable=True)

    # Gateway (Mercado Pago)
    mercadopago_preference_id = db.Column(db.String(100), nullable=True)
    mercadopago_payment_id = db.Column(db.String(100), nullable=True)

    # PIX nativo
    pix_qr_code = db.Column(db.Text, nullable=True)
    pix_copia_cola = db.Column(db.Text, nullable=True)
    pix_expiracao = db.Column(db.DateTime, nullable=True)

    # Registro pelo motorista (cobrança presencial)
    registrado_por_motorista = db.Column(db.Boolean, default=False)
    motorista_registrou_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)

    # Comprovante
    comprovante_enviado_email = db.Column(db.Boolean, default=False)
    comprovante_enviado_whatsapp = db.Column(db.Boolean, default=False)

    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    pago_em = db.Column(db.DateTime, nullable=True)

    STATUS_LABELS = {
        'pendente': ('Pendente', 'warning'),
        'aguardando': ('Aguardando Pagamento', 'info'),
        'aprovado': ('Aprovado', 'success'),
        'recusado': ('Recusado', 'danger'),
        'estornado': ('Estornado', 'secondary'),
        'cancelado': ('Cancelado', 'dark'),
    }

    METODO_LABELS = {
        'pix': 'PIX',
        'cartao_credito': 'Cartão de Crédito',
        'cartao_debito': 'Cartão de Débito',
        'dinheiro': 'Dinheiro',
        'transferencia': 'Transferência Bancária',
    }

    def gerar_codigo(self):
        self.codigo = f'PAG{secrets.token_hex(4).upper()}'

    @property
    def status_label(self):
        return self.STATUS_LABELS.get(self.status, (self.status, 'secondary'))

    @property
    def metodo_label(self):
        return self.METODO_LABELS.get(self.metodo, self.metodo)

    def to_dict(self):
        return {
            'id': self.id,
            'codigo': self.codigo,
            'tipo': self.tipo,
            'metodo': self.metodo,
            'valor': self.valor,
            'status': self.status,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'pago_em': self.pago_em.isoformat() if self.pago_em else None,
        }

    def __repr__(self):
        return f'<Payment {self.codigo} R${self.valor} [{self.status}]>'
