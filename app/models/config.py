from datetime import datetime
from app import db


class SystemConfig(db.Model):
    __tablename__ = 'system_configs'

    id = db.Column(db.Integer, primary_key=True)
    chave = db.Column(db.String(100), unique=True, nullable=False, index=True)
    valor = db.Column(db.Text, nullable=True)
    descricao = db.Column(db.String(300), nullable=True)
    tipo = db.Column(db.String(20), default='texto')  # texto | numero | booleano | json
    grupo = db.Column(db.String(50), default='geral')
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    @classmethod
    def get(cls, chave, default=None):
        item = cls.query.filter_by(chave=chave).first()
        if item is None:
            return default
        if item.tipo == 'numero':
            try:
                return float(item.valor)
            except (TypeError, ValueError):
                return default
        if item.tipo == 'booleano':
            return str(item.valor).lower() in ('true', '1', 'sim', 'yes')
        return item.valor or default

    @classmethod
    def set(cls, chave, valor, tipo='texto', descricao=None, grupo='geral'):
        item = cls.query.filter_by(chave=chave).first()
        if item is None:
            item = cls(chave=chave, tipo=tipo, descricao=descricao, grupo=grupo)
            db.session.add(item)
        item.valor = str(valor)
        db.session.commit()

    def __repr__(self):
        return f'<SystemConfig {self.chave}={self.valor}>'
