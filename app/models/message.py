from datetime import datetime
from app import db


class MessageLog(db.Model):
    __tablename__ = 'message_logs'

    id = db.Column(db.Integer, primary_key=True)
    canal = db.Column(db.String(20), nullable=False)  # whatsapp | email | ambos
    template_nome = db.Column(db.String(100), nullable=True)
    destinatario_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)
    destinatario_nome = db.Column(db.String(120), nullable=False)
    destinatario_contato = db.Column(db.String(150), nullable=False)
    assunto = db.Column(db.String(200), nullable=True)
    corpo = db.Column(db.Text, nullable=False)
    status = db.Column(db.String(20), default='enviado')  # enviado | erro
    erro_msg = db.Column(db.Text, nullable=True)
    enviado_por_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)
    enviado_em = db.Column(db.DateTime, default=datetime.utcnow)

    destinatario = db.relationship('User', foreign_keys=[destinatario_id], backref='mensagens_recebidas')
    enviado_por = db.relationship('User', foreign_keys=[enviado_por_id])
