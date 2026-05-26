from datetime import datetime
from app import db


class MediaItem(db.Model):
    __tablename__ = 'media_items'

    id = db.Column(db.Integer, primary_key=True)
    titulo = db.Column(db.String(150), nullable=True)
    descricao = db.Column(db.Text, nullable=True)
    tipo = db.Column(db.String(10), nullable=False, default='imagem')  # imagem | video
    arquivo = db.Column(db.String(255), nullable=True)   # arquivo local (uploads)
    url_externa = db.Column(db.String(500), nullable=True)  # YouTube, Vimeo etc.
    alt_text = db.Column(db.String(200), nullable=True)

    # Onde aparece: carousel | galeria | servico | banner
    secao = db.Column(db.String(30), nullable=False, default='carousel')

    ativo = db.Column(db.Boolean, default=True)
    ordem = db.Column(db.Integer, default=0)
    link_destino = db.Column(db.String(300), nullable=True)  # link ao clicar no banner

    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    @property
    def src(self):
        if self.arquivo:
            return f'/static/uploads/carousel/{self.arquivo}'
        return self.url_externa or ''

    @property
    def is_video(self):
        return self.tipo == 'video'

    @property
    def is_youtube(self):
        return self.url_externa and ('youtube.com' in self.url_externa or 'youtu.be' in self.url_externa)

    def youtube_embed(self):
        if not self.url_externa:
            return None
        url = self.url_externa
        if 'youtu.be/' in url:
            vid_id = url.split('youtu.be/')[-1].split('?')[0]
        elif 'v=' in url:
            vid_id = url.split('v=')[-1].split('&')[0]
        else:
            return url
        return f'https://www.youtube.com/embed/{vid_id}?autoplay=0&rel=0'

    def to_dict(self):
        return {
            'id': self.id,
            'titulo': self.titulo,
            'tipo': self.tipo,
            'src': self.src,
            'url_externa': self.url_externa,
            'secao': self.secao,
            'ativo': self.ativo,
            'ordem': self.ordem,
        }

    def __repr__(self):
        return f'<MediaItem [{self.tipo}] {self.titulo}>'
