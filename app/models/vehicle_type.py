from datetime import datetime
from app import db


class VehicleType(db.Model):
    __tablename__ = 'vehicle_types'

    id = db.Column(db.Integer, primary_key=True)
    nome = db.Column(db.String(100), nullable=False)
    descricao = db.Column(db.String(300), nullable=True)
    icone = db.Column(db.String(50), default='bi-car-front')
    capacidade_min = db.Column(db.Integer, default=1)
    capacidade_max = db.Column(db.Integer, nullable=False, default=4)
    multiplicador = db.Column(db.Float, default=1.0)
    ativo = db.Column(db.Boolean, default=True)
    ordem = db.Column(db.Integer, default=0)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            'id': self.id,
            'nome': self.nome,
            'descricao': self.descricao or '',
            'icone': self.icone,
            'capacidade_min': self.capacidade_min,
            'capacidade_max': self.capacidade_max,
            'multiplicador': self.multiplicador,
        }

    def __repr__(self):
        return f'<VehicleType {self.nome} ({self.capacidade_min}-{self.capacidade_max} pax)>'
