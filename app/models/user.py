from datetime import datetime
from flask_login import UserMixin
from app import db
import bcrypt


class User(UserMixin, db.Model):
    __tablename__ = 'users'

    id = db.Column(db.Integer, primary_key=True)
    nome = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(150), unique=True, nullable=False, index=True)
    telefone = db.Column(db.String(20), nullable=False)
    cpf = db.Column(db.String(14), unique=True, nullable=True)
    senha_hash = db.Column(db.String(255), nullable=False)
    foto_perfil = db.Column(db.String(255), nullable=True)
    role = db.Column(db.String(20), nullable=False, default='cliente')  # cliente | admin | motorista
    ativo = db.Column(db.Boolean, default=True, nullable=False)
    email_verificado = db.Column(db.Boolean, default=False)
    token_verificacao = db.Column(db.String(100), nullable=True)
    token_recuperacao = db.Column(db.String(100), nullable=True)
    token_expiracao = db.Column(db.DateTime, nullable=True)
    idioma = db.Column(db.String(5), default='pt')
    push_whatsapp = db.Column(db.Boolean, default=True)
    push_email = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    ultimo_login = db.Column(db.DateTime, nullable=True)

    # Relacionamentos
    enderecos = db.relationship('Address', backref='usuario', lazy='dynamic',
                                 foreign_keys='Address.user_id')
    corridas_cliente = db.relationship('Ride', backref='cliente', lazy='dynamic',
                                        foreign_keys='Ride.cliente_id')
    pagamentos = db.relationship('Payment', backref='usuario', lazy='dynamic',
                                    foreign_keys='Payment.user_id')

    def set_password(self, senha):
        salt = bcrypt.gensalt(rounds=12)
        self.senha_hash = bcrypt.hashpw(senha.encode('utf-8'), salt).decode('utf-8')

    def check_password(self, senha):
        return bcrypt.checkpw(senha.encode('utf-8'), self.senha_hash.encode('utf-8'))

    @property
    def is_admin(self):
        return self.role == 'admin'

    @property
    def is_motorista(self):
        return self.role in ('admin', 'motorista')

    @property
    def nome_curto(self):
        partes = self.nome.strip().split()
        if len(partes) >= 2:
            return f'{partes[0]} {partes[-1]}'
        return self.nome

    def to_dict(self):
        return {
            'id': self.id,
            'nome': self.nome,
            'email': self.email,
            'telefone': self.telefone,
            'role': self.role,
            'foto_perfil': self.foto_perfil,
            'idioma': self.idioma,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }

    def __repr__(self):
        return f'<User {self.email} [{self.role}]>'
