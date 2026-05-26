from app import db


class FixedRoute(db.Model):
    __tablename__ = 'fixed_routes'

    id = db.Column(db.Integer, primary_key=True)
    origem = db.Column(db.String(200), nullable=False)
    destino = db.Column(db.String(200), nullable=False)
    valor = db.Column(db.Float, nullable=False)
    ativo = db.Column(db.Boolean, default=True, nullable=False)
    ordem = db.Column(db.Integer, default=0, nullable=False)

    def __repr__(self):
        return f'<FixedRoute {self.origem} → {self.destino} R${self.valor}>'
