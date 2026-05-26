from flask import Blueprint, render_template, abort, jsonify, request, current_app
from flask_login import login_required, current_user
from flask_socketio import join_room, emit
from app import db, socketio
from app.models.ride import Ride
from datetime import datetime
import jwt as pyjwt

tracking_bp = Blueprint('tracking', __name__)


def _verificar_token_tracking(token):
    try:
        payload = pyjwt.decode(token, current_app.config['JWT_SECRET'], algorithms=['HS256'])
        return payload.get('ride_id')
    except pyjwt.ExpiredSignatureError:
        return None
    except pyjwt.InvalidTokenError:
        return None


@tracking_bp.route('/corrida/<codigo>')
@login_required
def rastrear(codigo):
    corrida = Ride.query.filter_by(codigo=codigo).first_or_404()
    if corrida.cliente_id != current_user.id and not current_user.is_admin:
        abort(403)
    if corrida.status not in ('agendado', 'confirmado', 'em_andamento'):
        return render_template('tracking/aguardando.html', corrida=corrida)
    return render_template('tracking/mapa.html', corrida=corrida)


@tracking_bp.route('/acompanhe/<token>')
def acompanhe_me(token):
    """Link público de acompanhamento — enviado via WhatsApp."""
    corrida = Ride.query.filter_by(token_tracking=token).first_or_404()
    return render_template('tracking/acompanhe.html', corrida=corrida)


@tracking_bp.route('/familiar/<token>')
def rastrear_familiar(token):
    """Link público para familiar acompanhar a corrida em tempo real.
    Expira quando o cliente confirma a finalização da corrida."""
    corrida = Ride.query.filter_by(link_familiar_token=token).first_or_404()

    # Verificar expiração
    if corrida.link_familiar_expira_em and datetime.utcnow() > corrida.link_familiar_expira_em:
        abort(410)  # Gone

    # Verificar se corrida foi finalizada e cliente confirmou
    if corrida.cliente_confirmou_fim:
        abort(410)

    if corrida.status not in ('em_andamento', 'confirmado'):
        return render_template('tracking/aguardando.html', corrida=corrida)

    return render_template('tracking/acompanhe.html', corrida=corrida)


@tracking_bp.route('/gerar-link/<codigo>', methods=['POST'])
@login_required
def gerar_link_acompanhe(codigo):
    corrida = Ride.query.filter_by(codigo=codigo).first_or_404()
    if corrida.cliente_id != current_user.id and not current_user.is_admin:
        abort(403)
    if not corrida.token_tracking:
        corrida.gerar_token_tracking()
        db.session.commit()
    link = f'{request.host_url.rstrip("/")}/tracking/acompanhe/{corrida.token_tracking}'
    return jsonify({'link': link, 'token': corrida.token_tracking})


# ── Socket.IO ──────────────────────────────────────────────────────────────────
@socketio.on('join_tracking')
def on_join_tracking(data):
    codigo = data.get('codigo')
    if codigo:
        join_room(f'ride_{codigo}')


@socketio.on('update_location')
def on_update_location(data):
    """Recebe localização do motorista e retransmite para sala."""
    codigo = data.get('codigo')
    lat = data.get('lat')
    lng = data.get('lng')
    velocidade = data.get('velocidade')

    if not codigo or lat is None or lng is None:
        return

    corrida = Ride.query.filter_by(codigo=codigo).first()
    if corrida and corrida.status == 'em_andamento':
        corrida.lat_atual = lat
        corrida.lng_atual = lng
        corrida.velocidade_atual = velocidade
        corrida.ultima_atualizacao_gps = datetime.utcnow()
        db.session.commit()

        emit('location_update', {
            'lat': lat,
            'lng': lng,
            'velocidade': velocidade,
            'timestamp': datetime.utcnow().isoformat(),
        }, room=f'ride_{codigo}')


# ── API REST de localização (fallback sem Socket.IO) ──────────────────────────
@tracking_bp.route('/api/location/<codigo>', methods=['POST'])
def api_update_location(codigo):
    corrida = Ride.query.filter_by(codigo=codigo).first_or_404()
    data = request.get_json()
    if not data:
        abort(400)
    corrida.lat_atual = data.get('lat', corrida.lat_atual)
    corrida.lng_atual = data.get('lng', corrida.lng_atual)
    corrida.velocidade_atual = data.get('velocidade', corrida.velocidade_atual)
    corrida.ultima_atualizacao_gps = datetime.utcnow()
    db.session.commit()
    socketio.emit('location_update', {
        'lat': corrida.lat_atual,
        'lng': corrida.lng_atual,
        'velocidade': corrida.velocidade_atual,
        'timestamp': datetime.utcnow().isoformat(),
    }, room=f'ride_{codigo}')
    return jsonify({'ok': True})


@tracking_bp.route('/api/location/<codigo>', methods=['GET'])
def api_get_location(codigo):
    corrida = Ride.query.filter_by(codigo=codigo).first_or_404()
    return jsonify({
        'lat': corrida.lat_atual,
        'lng': corrida.lng_atual,
        'velocidade': corrida.velocidade_atual,
        'status': corrida.status,
        'timestamp': corrida.ultima_atualizacao_gps.isoformat() if corrida.ultima_atualizacao_gps else None,
    })
