from datetime import datetime
from app import db


class Address(db.Model):
    __tablename__ = 'addresses'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)

    apelido = db.Column(db.String(60), nullable=False)  # Casa, Trabalho, etc.
    logradouro = db.Column(db.String(200), nullable=False)
    numero = db.Column(db.String(20), nullable=True)
    complemento = db.Column(db.String(100), nullable=True)
    bairro = db.Column(db.String(100), nullable=True)
    cidade = db.Column(db.String(100), nullable=False)
    estado = db.Column(db.String(50), nullable=True)
    cep = db.Column(db.String(10), nullable=True)
    pais = db.Column(db.String(50), default='Brasil')
    lat = db.Column(db.Float, nullable=True)
    lng = db.Column(db.Float, nullable=True)

    favorito = db.Column(db.Boolean, default=False)
    icone = db.Column(db.String(30), default='bi-geo-alt')  # ícone Bootstrap Icons
    ativo = db.Column(db.Boolean, default=True)

    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    @property
    def endereco_completo(self):
        partes = [self.logradouro]
        if self.numero:
            partes.append(self.numero)
        if self.complemento:
            partes.append(self.complemento)
        if self.bairro:
            partes.append(self.bairro)
        partes.append(self.cidade)
        if self.estado:
            partes.append(self.estado)
        return ', '.join(partes)

    def to_dict(self):
        return {
            'id': self.id,
            'apelido': self.apelido,
            'logradouro': self.logradouro,
            'numero': self.numero,
            'complemento': self.complemento,
            'bairro': self.bairro,
            'cidade': self.cidade,
            'estado': self.estado,
            'cep': self.cep,
            'lat': self.lat,
            'lng': self.lng,
            'favorito': self.favorito,
            'endereco_completo': self.endereco_completo,
        }

    def __repr__(self):
        return f'<Address {self.apelido}: {self.logradouro}>'
