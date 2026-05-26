import os
from datetime import timedelta
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = os.path.abspath(os.path.dirname(__file__))


class Config:
    # ── Segurança ──────────────────────────────────────────────────────────────
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'dev-secret-key-mude-em-producao-32chars!'
    WTF_CSRF_ENABLED = True
    WTF_CSRF_TIME_LIMIT = 3600

    # ── Banco de Dados ─────────────────────────────────────────────────────────
    SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL') or \
        'sqlite:///' + os.path.join(BASE_DIR, 'sysagenda.db')
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = {
        'pool_pre_ping': True,
        'pool_recycle': 300,
    }

    # ── Sessão ─────────────────────────────────────────────────────────────────
    PERMANENT_SESSION_LIFETIME = timedelta(hours=8)
    SESSION_COOKIE_SECURE = False  # True em produção com HTTPS
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = 'Lax'
    REMEMBER_COOKIE_DURATION = timedelta(days=14)
    REMEMBER_COOKIE_HTTPONLY = True

    # ── Upload de Arquivos ─────────────────────────────────────────────────────
    UPLOAD_FOLDER = os.path.join(BASE_DIR, 'app', 'static', 'uploads')
    MAX_CONTENT_LENGTH = 50 * 1024 * 1024  # 50MB
    ALLOWED_IMAGE_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'webp'}
    ALLOWED_VIDEO_EXTENSIONS = {'mp4', 'webm', 'ogg'}

    # ── Email ──────────────────────────────────────────────────────────────────
    MAIL_SERVER = os.environ.get('MAIL_SERVER', 'smtp.gmail.com')
    MAIL_PORT = int(os.environ.get('MAIL_PORT', 587))
    MAIL_USE_TLS = os.environ.get('MAIL_USE_TLS', 'true').lower() == 'true'
    MAIL_USERNAME = os.environ.get('MAIL_USERNAME', '')
    MAIL_PASSWORD = os.environ.get('MAIL_PASSWORD', '')
    MAIL_DEFAULT_SENDER = os.environ.get('MAIL_DEFAULT_SENDER', '')
    MAIL_REMETENTE_NOME = os.environ.get('MAIL_REMETENTE_NOME', 'Taxi da Balada')

    # ── WhatsApp / Evolution API ───────────────────────────────────────────────
    EVOLUTION_API_URL = os.environ.get('EVOLUTION_API_URL', 'http://localhost:8080')
    EVOLUTION_API_KEY = os.environ.get('EVOLUTION_API_KEY', '')
    EVOLUTION_INSTANCE = os.environ.get('EVOLUTION_INSTANCE', 'taxidabalada')
    WHATSAPP_DIRETO = os.environ.get('WHATSAPP_DIRETO', '+5500000000000')

    # ── Stripe / Pagamentos ────────────────────────────────────────────────────
    STRIPE_PUBLIC_KEY = os.environ.get('STRIPE_PUBLIC_KEY', '')
    STRIPE_SECRET_KEY = os.environ.get('STRIPE_SECRET_KEY', '')
    STRIPE_WEBHOOK_SECRET = os.environ.get('STRIPE_WEBHOOK_SECRET', '')
    
    # ── Mercado Pago / Pagamentos ────────────────────────────────────────────────
    MERCADO_PAGO_ACCESS_TOKEN = os.environ.get('MERCADO_PAGO_ACCESS_TOKEN', '')
    MERCADO_PAGO_PUBLIC_KEY = os.environ.get('MERCADO_PAGO_PUBLIC_KEY', '')
    MERCADO_PAGO_WEBHOOK_SECRET = os.environ.get('MERCADO_PAGO_WEBHOOK_SECRET', '')
    
    PERCENTUAL_ENTRADA = float(os.environ.get('PERCENTUAL_ENTRADA', 0.30))  # 30%
    
    # ── URL base do site (para gerar links absolutos em produção) ────────────
    SERVER_BASE_URL = os.environ.get('SERVER_BASE_URL', '')

    # ── JWT para tracking ──────────────────────────────────────────────────────
    JWT_SECRET = os.environ.get('JWT_SECRET') or 'jwt-secret-tracking-mude-em-producao!'
    JWT_EXPIRATION_HOURS = 24

    # ── i18n / Babel ───────────────────────────────────────────────────────────
    LANGUAGES = ['pt', 'en', 'es']
    BABEL_DEFAULT_LOCALE = 'pt'
    BABEL_DEFAULT_TIMEZONE = 'America/Sao_Paulo'

    # ── Configurações do Sistema ───────────────────────────────────────────────
    NOME_EMPRESA = os.environ.get('NOME_EMPRESA', 'Taxi da Balada')
    SLOGAN = os.environ.get('SLOGAN', 'Sua viagem, nosso compromisso')
    TELEFONE_CONTATO = os.environ.get('TELEFONE_CONTATO', '+55 (00) 00000-0000')
    EMAIL_CONTATO = os.environ.get('EMAIL_CONTATO', 'contato@taxidabalada.com.br')
    CIDADE_BASE = os.environ.get('CIDADE_BASE', 'São Paulo, SP')
    GOOGLE_MAPS_API_KEY = os.environ.get('GOOGLE_MAPS_API_KEY', '')
    VALOR_KM_URBANO = float(os.environ.get('VALOR_KM_URBANO', 3.50))
    VALOR_KM_VIAGEM = float(os.environ.get('VALOR_KM_VIAGEM', 2.80))
    VALOR_BANDEIRADA = float(os.environ.get('VALOR_BANDEIRADA', 5.50))
    VALOR_HORA_ESPERA = float(os.environ.get('VALOR_HORA_ESPERA', 35.00))


class DevelopmentConfig(Config):
    DEBUG = True
    SQLALCHEMY_ECHO = False


class ProductionConfig(Config):
    DEBUG = False
    SESSION_COOKIE_SECURE = True
    SQLALCHEMY_ECHO = False


class TestingConfig(Config):
    TESTING = True
    SQLALCHEMY_DATABASE_URI = 'sqlite:///:memory:'
    WTF_CSRF_ENABLED = False


config = {
    'development': DevelopmentConfig,
    'production': ProductionConfig,
    'testing': TestingConfig,
    'default': DevelopmentConfig,
}
