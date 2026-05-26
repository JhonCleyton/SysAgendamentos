import os
import json as _json
from datetime import datetime, timedelta
from flask import (Blueprint, render_template, redirect, url_for, flash,
                   request, current_app, jsonify)
from flask_login import login_required, current_user
from app import db
from app.models.ride import Ride
from app.models.user import User
from app.models.payment import Payment
from app.models.address import Address
from app.models.service import Service
from app.models.vehicle_type import VehicleType
from app.models.config import SystemConfig
from app.models.ticket import Ticket, TicketMessage
from app.models.driver import DriverProfile
from app.utils.helpers import salvar_arquivo, paginar

client_bp = Blueprint('client', __name__)


def _cliente_required(f):
    from functools import wraps
    @wraps(f)
    def decorated(*args, **kwargs):
        if not current_user.is_authenticated:
            return redirect(url_for('auth.login'))
        return f(*args, **kwargs)
    return decorated


@client_bp.route('/dashboard')
@login_required
def dashboard():
    corridas_recentes = (Ride.query
                         .filter_by(cliente_id=current_user.id)
                         .order_by(Ride.created_at.desc())
                         .limit(5).all())
    total_corridas = Ride.query.filter_by(cliente_id=current_user.id).count()
    agendadas = Ride.query.filter_by(cliente_id=current_user.id, status='agendado').count()
    em_andamento = Ride.query.filter_by(cliente_id=current_user.id, status='em_andamento').first()
    return render_template('client/dashboard.html',
                           corridas_recentes=corridas_recentes,
                           total_corridas=total_corridas,
                           agendadas=agendadas,
                           em_andamento=em_andamento)


@client_bp.route('/perfil', methods=['GET', 'POST'])
@login_required
def perfil():
    if request.method == 'POST':
        current_user.nome = request.form.get('nome', current_user.nome).strip()
        current_user.telefone = request.form.get('telefone', current_user.telefone).strip()
        current_user.idioma = request.form.get('idioma', 'pt')
        current_user.push_whatsapp = request.form.get('push_whatsapp') == 'on'
        current_user.push_email = request.form.get('push_email') == 'on'

        # Foto de perfil
        foto = request.files.get('foto_perfil')
        if foto and foto.filename:
            nome_arquivo = salvar_arquivo(foto, 'profile',
                                          current_app.config['ALLOWED_IMAGE_EXTENSIONS'])
            if nome_arquivo:
                current_user.foto_perfil = nome_arquivo
            else:
                flash('Formato de imagem inválido.', 'warning')

        # Alterar senha
        senha_atual = request.form.get('senha_atual', '')
        nova_senha = request.form.get('nova_senha', '')
        if senha_atual and nova_senha:
            if not current_user.check_password(senha_atual):
                flash('Senha atual incorreta.', 'danger')
                return render_template('client/perfil.html')
            if len(nova_senha) < 8:
                flash('Nova senha deve ter ao menos 8 caracteres.', 'danger')
                return render_template('client/perfil.html')
            current_user.set_password(nova_senha)

        db.session.commit()
        flash('Perfil atualizado com sucesso!', 'success')
        return redirect(url_for('client.perfil'))

    return render_template('client/perfil.html')


@client_bp.route('/historico')
@login_required
def historico():
    page = request.args.get('page', 1, type=int)
    tipo = request.args.get('tipo', '')
    status = request.args.get('status', '')

    query = Ride.query.filter_by(cliente_id=current_user.id)
    if tipo:
        query = query.filter_by(tipo=tipo)
    if status:
        query = query.filter_by(status=status)

    corridas = query.order_by(Ride.created_at.desc()).paginate(page=page, per_page=10)
    return render_template('client/historico.html', corridas=corridas, tipo=tipo, status=status)


@client_bp.route('/corrida/<codigo>')
@login_required
def detalhe_corrida(codigo):
    corrida = Ride.query.filter_by(codigo=codigo, cliente_id=current_user.id).first_or_404()
    pagamentos = Payment.query.filter_by(ride_id=corrida.id).order_by(Payment.created_at.desc()).all()
    return render_template('client/detalhe_corrida.html', corrida=corrida, pagamentos=pagamentos)


@client_bp.route('/corrida/<codigo>/confirmar-fim', methods=['POST'])
@login_required
def confirmar_fim_corrida(codigo):
    """Cliente confirma que a corrida foi finalizada corretamente."""
    corrida = Ride.query.filter_by(codigo=codigo, cliente_id=current_user.id).first_or_404()

    if corrida.status != 'concluido' or not corrida.finalizada_pelo_motorista_em:
        flash('Esta corrida não está aguardando confirmação.', 'warning')
        return redirect(url_for('client.detalhe_corrida', codigo=codigo))

    corrida.cliente_confirmou_fim = True
    corrida.cliente_confirmou_fim_em = datetime.utcnow()

    # Expirar link familiar
    if corrida.link_familiar_token:
        corrida.link_familiar_expira_em = datetime.utcnow()

    db.session.commit()
    flash('Corrida confirmada! Obrigado pela avaliação.', 'success')
    return redirect(url_for('client.detalhe_corrida', codigo=codigo))


@client_bp.route('/corrida/<codigo>/link-familiar', methods=['POST'])
@login_required
def gerar_link_familiar(codigo):
    """Cliente gera link de rastreamento para familiar."""
    corrida = Ride.query.filter_by(codigo=codigo, cliente_id=current_user.id).first_or_404()

    if corrida.status not in ('agendado', 'confirmado', 'em_andamento'):
        return jsonify({'error': 'Corrida não está em andamento'}), 400

    if not corrida.link_familiar_token:
        corrida.gerar_link_familiar()
        corrida.link_familiar_expira_em = datetime.utcnow() + timedelta(hours=24)
        db.session.commit()

    base_url = current_app.config.get('SERVER_BASE_URL', request.host_url.rstrip('/'))
    link = f"{base_url}/tracking/familiar/{corrida.link_familiar_token}"
    return jsonify({'link': link})


@client_bp.route('/agendar', methods=['GET', 'POST'])
@login_required
def agendar():
    # Bloquear admin e motorista de fazer agendamentos
    if current_user.role in ('admin', 'motorista'):
        flash('Motoristas e administradores não fazem agendamentos pelo sistema.', 'warning')
        if current_user.role == 'admin':
            return redirect(url_for('admin.dashboard'))
        return redirect(url_for('driver.dashboard'))

    from app.models.fixed_route import FixedRoute
    servicos = Service.query.filter_by(ativo=True).order_by(Service.ordem).all()
    enderecos_fav = Address.query.filter_by(user_id=current_user.id, ativo=True).all()
    veiculos = VehicleType.query.filter_by(ativo=True).order_by(VehicleType.ordem).all()
    veiculos_tipos = [v.to_dict() for v in veiculos]
    motoristas = DriverProfile.query.join(User).filter(
        User.role == 'motorista', User.ativo == True, DriverProfile.disponivel == True
    ).all()
    rotas_fixas = FixedRoute.query.filter_by(ativo=True).order_by(FixedRoute.ordem).all()
    pct_entrada = float(SystemConfig.get('percentual_entrada') or
                        current_app.config.get('PERCENTUAL_ENTRADA', 0.30))
    pct_sazonal = float(SystemConfig.get('percentual_sazonal') or 0)
    # Preços padrão da tabela administrativa
    preco_base = float(SystemConfig.get('valor_bandeirada') or 5.50)
    preco_km = float(SystemConfig.get('valor_km_urbano') or 3.50)

    if request.method == 'POST':
        tipo = request.form.get('tipo', 'urbano')
        service_id = request.form.get('service_id', type=int)
        fixed_route_id = request.form.get('fixed_route_id', type=int)
        origem = request.form.get('origem_endereco', '').strip()
        origem_lat = request.form.get('origem_lat', type=float)
        origem_lng = request.form.get('origem_lng', type=float)
        destino = request.form.get('destino_endereco', '').strip()
        destino_lat = request.form.get('destino_lat', type=float)
        destino_lng = request.form.get('destino_lng', type=float)
        data_hora = request.form.get('agendada_para', '')
        passageiros = request.form.get('passageiros', 1, type=int)
        observacoes = request.form.get('observacoes', '').strip()
        distancia_km = request.form.get('distancia_km', type=float) or 0
        valor_total = request.form.get('valor_total', type=float) or 0
        veiculo_tipo_id = request.form.get('veiculo_tipo_id', type=int)
        motorista_id = request.form.get('motorista_id', type=int)
        tour_horas = request.form.get('tour_horas', type=float)

        # Se rota fixa foi selecionada, preenche origem/destino/valor automaticamente
        if fixed_route_id:
            rota = FixedRoute.query.get(fixed_route_id)
            if rota:
                origem = rota.origem
                destino = rota.destino
                valor_total = round(rota.valor * (1 + pct_sazonal / 100), 2)
                distancia_km = 0

        if not origem or not destino:
            flash('Informe origem e destino.', 'danger')
            return render_template('client/agendar.html', servicos=servicos,
                                   enderecos_fav=enderecos_fav, veiculos_tipos=veiculos_tipos,
                                   motoristas=motoristas, pct_entrada=pct_entrada, pct_sazonal=pct_sazonal,
                                   preco_base=preco_base, preco_km=preco_km, rotas_fixas=rotas_fixas)

        agendada_para = None
        if data_hora:
            try:
                agendada_para = datetime.strptime(data_hora, '%Y-%m-%dT%H:%M')
            except ValueError:
                flash('Data/hora inválida.', 'danger')
                return render_template('client/agendar.html', servicos=servicos,
                                       enderecos_fav=enderecos_fav, veiculos_tipos=veiculos_tipos,
                                       motoristas=motoristas, pct_entrada=pct_entrada, pct_sazonal=pct_sazonal,
                                       preco_base=preco_base, preco_km=preco_km, rotas_fixas=rotas_fixas)

        # Valida e aplica multiplicador do veículo (server-side guard)
        veiculo = VehicleType.query.get(veiculo_tipo_id) if veiculo_tipo_id else None
        if veiculo and distancia_km > 0:
            servico = Service.query.get(service_id) if service_id else None
            base = (servico.valor_base + servico.valor_por_km * distancia_km) if servico else (preco_base + preco_km * distancia_km)
            valor_total = round(base * veiculo.multiplicador, 2)

        # Waypoints (paradas intermediárias)
        waypoints_json = request.form.get('waypoints_json', '').strip()
        waypoints_data = None
        if waypoints_json:
            try:
                waypoints_data = _json.loads(waypoints_json)
            except (ValueError, TypeError):
                waypoints_data = None

        # Duração estimada (do frontend via OSRM)
        duracao_min = request.form.get('duracao_min', type=int)
        if not duracao_min and distancia_km > 0:
            duracao_min = max(15, int(distancia_km * 2.5))  # estimativa fallback

        # Tour por horas → duração em minutos
        if tour_horas and tour_horas > 0:
            duracao_min = int(tour_horas * 60)

        corrida = Ride(
            tipo=tipo,
            cliente_id=current_user.id,
            origem_endereco=origem,
            origem_lat=origem_lat,
            origem_lng=origem_lng,
            destino_endereco=destino,
            destino_lat=destino_lat,
            destino_lng=destino_lng,
            agendada_para=agendada_para,
            passageiros=passageiros,
            observacoes=observacoes,
            distancia_km=distancia_km,
            duracao_min=duracao_min,
            valor_total=valor_total,
            veiculo_tipo_id=veiculo.id if veiculo else None,
            waypoints=_json.dumps(waypoints_data) if waypoints_data else None,
            status='aguardando_pagamento',
        )
        corrida.gerar_codigo()

        servico_obj = Service.query.get(service_id) if service_id else None
        if servico_obj and servico_obj.exige_entrada:
            corrida.valor_entrada = round(valor_total * servico_obj.percentual_entrada, 2)

        # Motorista selecionado — verificar disponibilidade
        if motorista_id:
            motorista = User.query.filter_by(id=motorista_id, role='motorista', ativo=True).first()
            if motorista:
                dp = motorista.driver_profile
                # Verificar conflito de horário
                if agendada_para and dp:
                    margem_retorno = 60  # minutos de margem para retorno
                    dur_total = (duracao_min or 60) + margem_retorno
                    if dp.tem_conflito(agendada_para, dur_total):
                        flash('Este motorista já possui corrida agendada nesse horário. '
                              'Escolha outro horário ou outro motorista.', 'danger')
                        return render_template('client/agendar.html', servicos=servicos,
                                               enderecos_fav=enderecos_fav, veiculos_tipos=veiculos_tipos,
                                               motoristas=motoristas, pct_entrada=pct_entrada, pct_sazonal=pct_sazonal,
                                               preco_base=preco_base, preco_km=preco_km, rotas_fixas=rotas_fixas)

                corrida.motorista_id = motorista.id
                # Prazo de aceite: 48h antes da data agendada ou 24h a partir de agora
                if corrida.agendada_para:
                    corrida.prazo_aceite = corrida.agendada_para - timedelta(hours=48)
                    if corrida.prazo_aceite < datetime.utcnow():
                        corrida.prazo_aceite = datetime.utcnow() + timedelta(hours=24)
                else:
                    corrida.prazo_aceite = datetime.utcnow() + timedelta(hours=24)

        # Tour por horas
        if tour_horas and tour_horas > 0:
            corrida.tour_horas = tour_horas

        if not (servico_obj and servico_obj.exige_entrada) and valor_total > 0:
            pct = float(SystemConfig.get('percentual_entrada') or
                        current_app.config.get('PERCENTUAL_ENTRADA', 0.30))
            if pct > 0:
                corrida.valor_entrada = round(valor_total * pct, 2)

        db.session.add(corrida)
        db.session.commit()

        # Notifica admin via WhatsApp sobre novo agendamento
        try:
            from app.utils.whatsapp_service import notificar_admin_novo_agendamento
            notificar_admin_novo_agendamento(corrida)
        except Exception:
            pass

        flash(f'Agendamento #{corrida.codigo} criado! Realize o pagamento para confirmar.', 'info')

        # Sempre exige pagamento para confirmar
        if corrida.valor_entrada:
            return redirect(url_for('payment.checkout', ride_codigo=corrida.codigo, tipo='entrada'))
        return redirect(url_for('payment.checkout', ride_codigo=corrida.codigo, tipo='total'))

    return render_template('client/agendar.html', servicos=servicos,
                           enderecos_fav=enderecos_fav, veiculos_tipos=veiculos_tipos,
                           motoristas=motoristas, pct_entrada=pct_entrada, pct_sazonal=pct_sazonal,
                           preco_base=preco_base, preco_km=preco_km, rotas_fixas=rotas_fixas)


@client_bp.route('/pagamentos')
@login_required
def pagamentos():
    page = request.args.get('page', 1, type=int)
    pagamentos = (Payment.query.filter_by(user_id=current_user.id)
                  .order_by(Payment.created_at.desc())
                  .paginate(page=page, per_page=15))
    return render_template('client/pagamentos.html', pagamentos=pagamentos)


@client_bp.route('/enderecos')
@login_required
def enderecos():
    lista = Address.query.filter_by(user_id=current_user.id, ativo=True).order_by(
        Address.favorito.desc(), Address.apelido).all()
    return render_template('client/enderecos.html', enderecos=lista)


@client_bp.route('/enderecos/adicionar', methods=['POST'])
@login_required
def adicionar_endereco():
    apelido = request.form.get('apelido', '').strip()
    logradouro = request.form.get('logradouro', '').strip()
    numero = request.form.get('numero', '').strip()
    complemento = request.form.get('complemento', '').strip()
    bairro = request.form.get('bairro', '').strip()
    cidade = request.form.get('cidade', '').strip()
    estado = request.form.get('estado', '').strip()
    cep = request.form.get('cep', '').strip()
    lat = request.form.get('lat', type=float)
    lng = request.form.get('lng', type=float)

    if not apelido or not logradouro or not cidade:
        flash('Preencha pelo menos apelido, logradouro e cidade.', 'danger')
        return redirect(url_for('client.enderecos'))

    addr = Address(
        user_id=current_user.id,
        apelido=apelido,
        logradouro=logradouro,
        numero=numero,
        complemento=complemento,
        bairro=bairro,
        cidade=cidade,
        estado=estado,
        cep=cep,
        lat=lat,
        lng=lng,
    )
    db.session.add(addr)
    db.session.commit()
    flash('Endereço adicionado!', 'success')
    return redirect(url_for('client.enderecos'))


@client_bp.route('/enderecos/<int:addr_id>/remover', methods=['POST'])
@login_required
def remover_endereco(addr_id):
    addr = Address.query.filter_by(id=addr_id, user_id=current_user.id).first_or_404()
    addr.ativo = False
    db.session.commit()
    flash('Endereço removido.', 'info')
    return redirect(url_for('client.enderecos'))


@client_bp.route('/corrida/<codigo>/cancelar', methods=['POST'])
@login_required
def cancelar_corrida(codigo):
    corrida = Ride.query.filter_by(codigo=codigo, cliente_id=current_user.id).first_or_404()

    if corrida.status == 'cancelado':
        flash('Esta corrida já está cancelada.', 'warning')
        return redirect(url_for('client.detalhe_corrida', codigo=codigo))

    if corrida.status in ('em_andamento', 'concluido'):
        flash('Não é possível cancelar uma corrida em andamento ou concluída.', 'danger')
        return redirect(url_for('client.detalhe_corrida', codigo=codigo))

    motivo = request.form.get('motivo', '').strip()
    sem_multa = corrida.pode_cancelar_sem_multa()
    multa = 0.0 if sem_multa else corrida.calcular_multa()

    pagamentos_pendentes = Payment.query.filter(
        Payment.ride_id == corrida.id,
        Payment.status.in_(['pendente', 'aguardando'])
    ).all()

    corrida.status = 'cancelado'
    corrida.cancelado_em = datetime.utcnow()
    corrida.cancelado_por = 'cliente'
    corrida.motivo_cancelamento = motivo
    corrida.multa_retida = multa if multa > 0 else None
    for pagamento in pagamentos_pendentes:
        pagamento.status = 'cancelado'
    db.session.commit()

    if multa > 0:
        flash(
            f'Agendamento #{corrida.codigo} cancelado. '
            f'Taxa de R$ {multa:.2f} retida conforme nossa política de cancelamento. '
            f'Dúvidas? Abra um ticket de suporte.',
            'warning'
        )
    else:
        flash(f'Agendamento #{corrida.codigo} cancelado. Nenhuma taxa foi retida.', 'info')

    return redirect(url_for('client.historico'))


# ── Suporte / Helpdesk ────────────────────────────────────────────────────

@client_bp.route('/suporte')
@login_required
def tickets():
    meus = (Ticket.query
            .filter_by(cliente_id=current_user.id)
            .order_by(Ticket.updated_at.desc())
            .all())
    return render_template('client/tickets.html', tickets=meus)


@client_bp.route('/suporte/novo', methods=['GET', 'POST'])
@login_required
def novo_ticket():
    ride_id = request.args.get('ride_id', type=int)
    ride = Ride.query.filter_by(id=ride_id, cliente_id=current_user.id).first() if ride_id else None

    if request.method == 'POST':
        assunto = request.form.get('assunto', '').strip()
        categoria = request.form.get('categoria', 'outro')
        ride_id_form = request.form.get('ride_id', type=int)
        mensagem_texto = request.form.get('mensagem', '').strip()

        if not assunto or not mensagem_texto:
            flash('Preencha assunto e mensagem.', 'danger')
            corridas = Ride.query.filter_by(cliente_id=current_user.id).order_by(Ride.created_at.desc()).limit(20).all()
            return render_template('client/form_ticket.html', ride=ride, corridas=corridas)

        ticket = Ticket(
            cliente_id=current_user.id,
            ride_id=ride_id_form or None,
            assunto=assunto,
            categoria=categoria,
        )
        ticket.gerar_codigo()
        db.session.add(ticket)
        db.session.flush()

        msg = TicketMessage(
            ticket_id=ticket.id,
            autor_id=current_user.id,
            mensagem=mensagem_texto,
            is_admin=False,
        )
        db.session.add(msg)
        db.session.commit()

        flash(f'Ticket #{ticket.codigo} aberto! Responderemos em breve.', 'success')
        return redirect(url_for('client.ticket_detalhe', codigo=ticket.codigo))

    corridas = Ride.query.filter_by(cliente_id=current_user.id).order_by(Ride.created_at.desc()).limit(20).all()
    return render_template('client/form_ticket.html', ride=ride, corridas=corridas)


@client_bp.route('/suporte/<codigo>', methods=['GET', 'POST'])
@login_required
def ticket_detalhe(codigo):
    ticket = Ticket.query.filter_by(codigo=codigo, cliente_id=current_user.id).first_or_404()

    if request.method == 'POST':
        if ticket.status in ('resolvido', 'fechado'):
            flash('Este ticket está fechado. Abra um novo caso precise.', 'warning')
            return redirect(url_for('client.ticket_detalhe', codigo=codigo))

        texto = request.form.get('mensagem', '').strip()
        if texto:
            msg = TicketMessage(
                ticket_id=ticket.id,
                autor_id=current_user.id,
                mensagem=texto,
                is_admin=False,
            )
            ticket.status = 'aberto'
            ticket.updated_at = datetime.utcnow()
            db.session.add(msg)
            db.session.commit()
        return redirect(url_for('client.ticket_detalhe', codigo=codigo))

    mensagens = ticket.mensagens.order_by(TicketMessage.created_at).all()
    for m in mensagens:
        if m.is_admin and not m.lido:
            m.lido = True
    db.session.commit()
    return render_template('client/ticket_detalhe.html', ticket=ticket, mensagens=mensagens)


@client_bp.route('/suporte/<codigo>/fechar', methods=['POST'])
@login_required
def fechar_ticket(codigo):
    ticket = Ticket.query.filter_by(codigo=codigo, cliente_id=current_user.id).first_or_404()
    ticket.status = 'fechado'
    ticket.updated_at = datetime.utcnow()
    db.session.commit()
    flash('Ticket fechado. Obrigado pelo contato!', 'info')
    return redirect(url_for('client.tickets'))


@client_bp.route('/corrida/<codigo>/avaliar', methods=['POST'])
@login_required
def avaliar_corrida(codigo):
    corrida = Ride.query.filter_by(codigo=codigo, cliente_id=current_user.id).first_or_404()
    if corrida.status != 'concluido':
        flash('Só é possível avaliar corridas concluídas.', 'warning')
        return redirect(url_for('client.detalhe_corrida', codigo=codigo))
    nota = request.form.get('nota', type=int)
    comentario = request.form.get('comentario', '').strip()
    if nota and 1 <= nota <= 5:
        corrida.avaliacao = nota
        corrida.comentario = comentario
        db.session.commit()
        flash('Avaliação enviada! Obrigado.', 'success')
    else:
        flash('Nota inválida.', 'danger')
    return redirect(url_for('client.detalhe_corrida', codigo=codigo))
