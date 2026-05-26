from flask import Blueprint, render_template, session, redirect, url_for, request, current_app
from app.models.media import MediaItem
from app.models.service import Service
from app.models.config import SystemConfig

main_bp = Blueprint('main', __name__)


@main_bp.route('/')
def index():
    carousel = MediaItem.query.filter_by(secao='carousel', ativo=True).order_by(MediaItem.ordem).all()
    servicos = Service.query.filter_by(ativo=True).order_by(Service.ordem).all()
    return render_template('landing/index.html',
                           carousel=carousel,
                           servicos=servicos)


@main_bp.route('/set-lang/<lang>')
def set_lang(lang):
    if lang in current_app.config['LANGUAGES']:
        session['lang'] = lang
    return redirect(request.referrer or url_for('main.index'))


@main_bp.route('/sobre')
def sobre():
    return render_template('landing/sobre.html')


@main_bp.route('/contato')
def contato():
    return render_template('landing/contato.html')


@main_bp.route('/privacidade')
def privacidade():
    return render_template('landing/privacidade.html')


@main_bp.route('/termos')
def termos():
    return render_template('landing/termos.html')
