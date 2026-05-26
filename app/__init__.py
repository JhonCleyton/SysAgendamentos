import os
from flask import Flask, request, session
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager
from flask_wtf.csrf import CSRFProtect
from flask_mail import Mail
from flask_babel import Babel
from flask_migrate import Migrate
from flask_socketio import SocketIO
from config import config

db = SQLAlchemy()
login_manager = LoginManager()
csrf = CSRFProtect()
mail = Mail()
babel = Babel()
migrate = Migrate()
socketio = SocketIO()


def get_locale():
    lang = session.get('lang')
    if lang in ['pt', 'en', 'es']:
        return lang
    return request.accept_languages.best_match(['pt', 'en', 'es']) or 'pt'


def create_app(config_name='default'):
    app = Flask(__name__, instance_relative_config=False)
    app.config.from_object(config[config_name])

    # ProxyFix para funcionar corretamente atrás do Nginx (gerar URLs https corretas)
    from werkzeug.middleware.proxy_fix import ProxyFix
    app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1, x_prefix=1)
    app.config['PREFERRED_URL_SCHEME'] = 'https'

    # Garante que os diretórios de upload existem
    os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
    os.makedirs(os.path.join(app.config['UPLOAD_FOLDER'], 'carousel'), exist_ok=True)
    os.makedirs(os.path.join(app.config['UPLOAD_FOLDER'], 'profile'), exist_ok=True)
    os.makedirs(os.path.join(app.config['UPLOAD_FOLDER'], 'mensagens'), exist_ok=True)

    # Extensões
    db.init_app(app)
    login_manager.init_app(app)

    # Configura CSRF
    csrf.init_app(app)

    # Configura CSP para permitir Mercado Pago, Google Maps, Leaflet e CDNs
    @app.after_request
    def set_csp_headers(response):
        # Permite scripts do próprio site, inline, CDNs, Google Maps e Mercado Pago
        csp = (
            "default-src 'self'; "
            "script-src 'self' 'unsafe-inline' 'unsafe-eval' "
            "https://*.mercadopago.com https://*.mercadopago.com.br https://sdk.mercadopago.com https://www.mercadopago.com.br "
            "https://cdn.jsdelivr.net https://unpkg.com https://code.jquery.com "
            "https://maps.googleapis.com https://*.googleapis.com; "
            "style-src 'self' 'unsafe-inline' "
            "https://*.mercadopago.com https://cdn.jsdelivr.net https://unpkg.com https://fonts.googleapis.com "
            "https://*.googleapis.com https://maps.googleapis.com; "
            "img-src 'self' data: https: blob: "
            "https://*.googleapis.com https://*.gstatic.com https://*.openstreetmap.org https://*.mercadopago.com; "
            "font-src 'self' data: https: https://fonts.gstatic.com https://cdn.jsdelivr.net; "
            "connect-src 'self' https://*.mercadopago.com https://*.mercadopago.com.br "
            "https://router.project-osrm.org https://nominatim.openstreetmap.org "
            "https://cdn.jsdelivr.net https://unpkg.com "
            "https://maps.googleapis.com https://*.googleapis.com; "
            "frame-src 'self' https://*.mercadopago.com https://*.mercadopago.com.br https://www.mercadopago.com.br; "
            "frame-ancestors 'self';"
        )
        response.headers['Content-Security-Policy'] = csp
        return response

    mail.init_app(app)
    babel.init_app(app, locale_selector=get_locale)
    migrate.init_app(app, db)
    socketio.init_app(app, cors_allowed_origins='*', async_mode='eventlet')

    # Login config
    login_manager.login_view = 'auth.login'
    login_manager.login_message = 'Por favor, faça login para acessar esta página.'
    login_manager.login_message_category = 'warning'

    # Registra blueprints
    from app.routes.main import main_bp
    from app.routes.auth import auth_bp
    from app.routes.client import client_bp
    from app.routes.admin import admin_bp
    from app.routes.services import services_bp
    from app.routes.tracking import tracking_bp
    from app.routes.api import api_bp
    from app.routes.payment import payment_bp
    from app.routes.driver import driver_bp

    app.register_blueprint(main_bp)
    app.register_blueprint(auth_bp, url_prefix='/auth')
    app.register_blueprint(client_bp, url_prefix='/cliente')
    app.register_blueprint(admin_bp, url_prefix='/admin')
    app.register_blueprint(driver_bp, url_prefix='/motorista')
    app.register_blueprint(services_bp, url_prefix='/servicos')
    app.register_blueprint(tracking_bp, url_prefix='/tracking')
    app.register_blueprint(api_bp, url_prefix='/api/v1')
    app.register_blueprint(payment_bp, url_prefix='/pagamento')

    # Webhook blueprint SEM CSRF - registrado separadamente
    from app.routes.payment import webhook_bp
    csrf.exempt(webhook_bp)
    app.register_blueprint(webhook_bp)

    # Jinja2 filtros customizados
    import json as _json
    @app.template_filter('from_json')
    def from_json_filter(value):
        """Parse JSON string to Python object."""
        if not value:
            return []
        try:
            return _json.loads(value)
        except (ValueError, TypeError):
            return []

    # Context processors globais
    from app.utils.context_processors import inject_globals
    app.context_processor(inject_globals)

    # Handlers de erro
    from app.utils.errors import register_error_handlers
    register_error_handlers(app)

    # Handler específico para CSRFError no webhook
    from flask_wtf.csrf import CSRFError
    @app.errorhandler(CSRFError)
    def handle_csrf_error(e):
        if request.path in ['/pagamento/webhook/mercadopago', '/pagamento/webhook/mercadopago/']:
            from flask import jsonify
            return jsonify({'received': True, 'csrf': 'ignored'}), 200
        # Para outras rotas, propaga o erro
        from flask import abort
        abort(400, description=str(e))

    # Scheduler de lembretes automáticos (apenas em produção e sem reloader)
    if not app.config.get('DEBUG') or os.environ.get('WERKZEUG_RUN_MAIN') == 'true':
        from app.utils.scheduler_service import init_scheduler
        init_scheduler(app)

    # User loader
    from app.models.user import User

    @login_manager.user_loader
    def load_user(user_id):
        return User.query.get(int(user_id))

    # CLI commands
    from app.commands import reset_dados_teste, reset_total_corridas
    app.cli.add_command(reset_dados_teste)
    app.cli.add_command(reset_total_corridas)

    return app
