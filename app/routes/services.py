from flask import Blueprint, render_template, jsonify, request
from app.models.service import Service

services_bp = Blueprint('services', __name__)


@services_bp.route('/')
def listar():
    urbanos = Service.query.filter_by(ativo=True, tipo='urbano').order_by(Service.ordem).all()
    viagens = Service.query.filter_by(ativo=True, tipo='viagem').order_by(Service.ordem).all()
    turisticos = Service.query.filter_by(ativo=True, tipo='turistico').order_by(Service.ordem).all()
    return render_template('services/lista.html',
                           urbanos=urbanos, viagens=viagens, turisticos=turisticos)


@services_bp.route('/<int:sid>')
def detalhe(sid):
    servico = Service.query.filter_by(id=sid, ativo=True).first_or_404()
    return render_template('services/detalhe.html', servico=servico)


@services_bp.route('/calcular', methods=['POST'])
def calcular_preco():
    data = request.get_json()
    service_id = data.get('service_id')
    distancia_km = float(data.get('distancia_km', 0))
    horas = float(data.get('horas', 0))

    servico = Service.query.get(service_id)
    if not servico:
        return jsonify({'erro': 'Serviço não encontrado'}), 404

    valor = servico.calcular_valor(distancia_km, horas)
    entrada = round(valor * servico.percentual_entrada, 2) if servico.exige_entrada else 0

    return jsonify({
        'valor_total': valor,
        'valor_entrada': entrada,
        'exige_entrada': servico.exige_entrada,
        'percentual_entrada': servico.percentual_entrada * 100,
    })
