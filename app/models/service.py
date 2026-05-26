from datetime import datetime
from app import db


class Service(db.Model):
    __tablename__ = 'services'

    id = db.Column(db.Integer, primary_key=True)
    nome = db.Column(db.String(120), nullable=False)
    descricao = db.Column(db.Text, nullable=True)
    tipo = db.Column(db.String(20), nullable=False, default='urbano')  # urbano | viagem | turistico
    ativo = db.Column(db.Boolean, default=True)
    icone = db.Column(db.String(50), default='bi-car-front')
    imagem = db.Column(db.String(255), nullable=True)

    # Precificação
    valor_base = db.Column(db.Float, default=0.0)
    valor_por_km = db.Column(db.Float, default=0.0)
    valor_por_hora = db.Column(db.Float, default=0.0)
    exige_entrada = db.Column(db.Boolean, default=False)
    percentual_entrada = db.Column(db.Float, default=0.30)
    exibir_valor = db.Column(db.Boolean, default=True)
    distancia_minima_km = db.Column(db.Float, default=0.0)
    distancia_maxima_km = db.Column(db.Float, nullable=True)

    # Roteiro turístico
    roteiro = db.Column(db.Text, nullable=True)
    duracao_horas = db.Column(db.Float, nullable=True)
    pontos_turisticos = db.Column(db.Text, nullable=True)  # JSON

    ordem = db.Column(db.Integer, default=0)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    @property
    def tipo_label(self):
        labels = {'urbano': 'Corrida Urbana', 'viagem': 'Viagem', 'turistico': 'Turístico'}
        return labels.get(self.tipo, self.tipo)

    def calcular_valor(self, distancia_km=0, horas=0):
        valor = self.valor_base
        valor += distancia_km * self.valor_por_km
        valor += horas * self.valor_por_hora
        return round(valor, 2)

    def to_dict(self):
        return {
            'id': self.id,
            'nome': self.nome,
            'descricao': self.descricao,
            'tipo': self.tipo,
            'valor_base': self.valor_base,
            'valor_por_km': self.valor_por_km,
            'exige_entrada': self.exige_entrada,
            'percentual_entrada': self.percentual_entrada,
            'ativo': self.ativo,
        }

    def __repr__(self):
        return f'<Service {self.nome}>'
