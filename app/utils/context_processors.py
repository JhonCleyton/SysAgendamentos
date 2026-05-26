from datetime import datetime
from flask import current_app, session
from app.models.config import SystemConfig
from app.utils.helpers import formatar_moeda, whatsapp_link
from app.utils.i18n import get_translator

STATUS_MAP = {
    'agendado':     ('Agendado', 'secondary'),
    'confirmado':   ('Confirmado', 'primary'),
    'em_andamento': ('Em Andamento', 'warning'),
    'concluido':    ('Concluído', 'success'),
    'cancelado':    ('Cancelado', 'danger'),
    'pendente':     ('Pendente', 'warning'),
    'aguardando':   ('Aguardando', 'info'),
    'aprovado':     ('Aprovado', 'success'),
    'recusado':     ('Recusado', 'danger'),
    'estornado':    ('Estornado', 'secondary'),
}


def inject_globals():
    def get_config(chave, default=''):
        try:
            val = SystemConfig.get(chave)
            if val is not None:
                return val
        except Exception:
            pass
        return current_app.config.get(chave.upper(), default)

    nome_empresa = get_config('nome_empresa', current_app.config.get('NOME_EMPRESA', 'Taxi da Balada'))
    slogan = get_config('slogan', current_app.config.get('SLOGAN', 'Sua viagem, nosso compromisso'))
    telefone = get_config('telefone_contato', current_app.config.get('TELEFONE_CONTATO', ''))
    whatsapp = get_config('whatsapp_direto', current_app.config.get('WHATSAPP_DIRETO', ''))
    email_contato = get_config('email_contato', current_app.config.get('EMAIL_CONTATO', ''))
    instagram = get_config('instagram', '')
    facebook = get_config('facebook', '')
    pix_chave = get_config('pix_chave', '')
    pix_beneficiario = get_config('pix_beneficiario', '')
    pix_cidade = get_config('pix_cidade', '')
    custodias_disponiveis = get_config('custodias_disponiveis', '20,30,50,100')
    idioma_atual = session.get('lang', 'pt')
    now = datetime.utcnow()
    t = get_translator(idioma_atual)

    return dict(
        g_nome_empresa=nome_empresa,
        g_slogan=slogan,
        g_telefone=telefone,
        g_whatsapp=whatsapp,
        g_whatsapp_link=whatsapp_link(whatsapp) if whatsapp else '#',
        g_email_contato=email_contato,
        g_instagram=instagram,
        g_facebook=facebook,
        g_pix_chave=pix_chave,
        g_pix_beneficiario=pix_beneficiario,
        g_pix_cidade=pix_cidade,
        g_custodias_disponiveis=custodias_disponiveis,
        g_idioma=idioma_atual,
        t=t,
        formatar_moeda=formatar_moeda,
        whatsapp_link=whatsapp_link,
        now=now,
        current_year=now.year,
        g_gmaps_key=current_app.config.get('GOOGLE_MAPS_API_KEY', ''),
    )
