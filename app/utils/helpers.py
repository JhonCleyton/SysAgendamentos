import os
import uuid
from flask import current_app
from werkzeug.utils import secure_filename


def salvar_arquivo(file_obj, subpasta, extensoes_permitidas):
    """Salva um arquivo de upload de forma segura e retorna o nome do arquivo."""
    if not file_obj or not file_obj.filename:
        return None
    ext = file_obj.filename.rsplit('.', 1)[-1].lower() if '.' in file_obj.filename else ''
    if ext not in extensoes_permitidas:
        return None
    nome = f'{uuid.uuid4().hex}.{ext}'
    destino = os.path.join(current_app.config['UPLOAD_FOLDER'], subpasta)
    os.makedirs(destino, exist_ok=True)
    file_obj.save(os.path.join(destino, nome))
    return nome


def paginar(query, page, per_page=20):
    return query.paginate(page=page, per_page=per_page, error_out=False)


def formatar_moeda(valor):
    if valor is None:
        return 'R$ 0,00'
    return f'R$ {valor:,.2f}'.replace(',', 'X').replace('.', ',').replace('X', '.')


def formatar_telefone(telefone):
    t = ''.join(c for c in str(telefone) if c.isdigit())
    if len(t) == 11:
        return f'({t[:2]}) {t[2:7]}-{t[7:]}'
    if len(t) == 10:
        return f'({t[:2]}) {t[2:6]}-{t[6:]}'
    return telefone


def whatsapp_link(numero, mensagem=''):
    t = ''.join(c for c in str(numero) if c.isdigit())
    if mensagem:
        import urllib.parse
        return f'https://wa.me/{t}?text={urllib.parse.quote(mensagem)}'
    return f'https://wa.me/{t}'
