from flask import Blueprint, jsonify, request
from flask_login import login_required, current_user
from app.models.ride import Ride
from app.models.service import Service
from app.models.address import Address

api_bp = Blueprint('api', __name__)


@api_bp.route('/servicos')
def api_servicos():
    servicos = Service.query.filter_by(ativo=True).order_by(Service.ordem).all()
    return jsonify([s.to_dict() for s in servicos])


@api_bp.route('/corridas/ativas')
@login_required
def corridas_ativas():
    corridas = Ride.query.filter_by(
        cliente_id=current_user.id,
        status='em_andamento'
    ).all()
    return jsonify([c.to_dict() for c in corridas])


@api_bp.route('/enderecos')
@login_required
def api_enderecos():
    enderecos = Address.query.filter_by(user_id=current_user.id, ativo=True).all()
    return jsonify([e.to_dict() for e in enderecos])


@api_bp.route('/calcular-rota', methods=['POST'])
def calcular_rota():
    """Retorna estimativa de distância e valor para uma rota."""
    data = request.get_json()
    origem_lat = data.get('origem_lat')
    origem_lng = data.get('origem_lng')
    destino_lat = data.get('destino_lat')
    destino_lng = data.get('destino_lng')
    service_id = data.get('service_id')

    if not all([origem_lat, origem_lng, destino_lat, destino_lng]):
        return jsonify({'erro': 'Coordenadas inválidas'}), 400

    try:
        import requests as _req
        osrm_url = (
            f'https://router.project-osrm.org/route/v1/driving/'
            f'{destino_lng},{destino_lat};{origem_lng},{origem_lat}'
            f'?overview=false'
        )
        r = _req.get(osrm_url, timeout=8)
        osrm = r.json()
        dist_km = osrm['routes'][0]['distance'] / 1000
        duracao_min = int(osrm['routes'][0]['duration'] / 60)
    except Exception:
        try:
            from geopy.distance import geodesic
            dist_km = geodesic((origem_lat, origem_lng), (destino_lat, destino_lng)).km * 1.3
        except Exception:
            dist_km = 0
        duracao_min = 0

    servico = Service.query.get(service_id)
    valor = servico.calcular_valor(dist_km) if servico else 0
    entrada = round(valor * servico.percentual_entrada, 2) if servico and servico.exige_entrada else 0

    return jsonify({
        'distancia_km': round(dist_km, 2),
        'duracao_min': duracao_min,
        'valor_estimado': valor,
        'valor_entrada': entrada,
        'exige_entrada': bool(servico and servico.exige_entrada),
    })


@api_bp.route('/health')
def health():
    return jsonify({'status': 'ok', 'version': '1.0.0'})
