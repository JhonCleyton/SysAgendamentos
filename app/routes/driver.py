import os
from datetime import datetime, timedelta, time
from functools import wraps
from flask import (Blueprint, render_template, redirect, url_for, flash,
                   request, current_app, jsonify, abort)
from flask_login import login_required, current_user
from app import db
from app.models.ride import Ride
from app.models.payment import Payment
from app.models.driver import DriverProfile, DriverAvailability
from app.models.user import User
from app.utils.helpers import salvar_arquivo

driver_bp = Blueprint('driver', __name__)


def motorista_required(f):
    """Decorator: permite apenas usuários com role 'motorista' ou 'admin'."""
    @wraps(f)
    def decorated(*args, **kwargs):
        if not current_user.is_authenticated:
            return redirect(url_for('auth.login'))
        if current_user.role not in ('motorista', 'admin'):
            flash('Acesso restrito a motoristas.', 'danger')
            return redirect(url_for('main.index'))
        return f(*args, **kwargs)
    return decorated


def _get_or_create_profile():
    """Retorna o DriverProfile do motorista logado, criando se necessário."""
    profile = DriverProfile.query.filter_by(user_id=current_user.id).first()
    if not profile:
        profile = DriverProfile(user_id=current_user.id)
        db.session.add(profile)
        db.session.commit()
    return profile


# ── Dashboard ────────────────────────────────────────────────────────────────

@driver_bp.route('/dashboard')
@login_required
@motorista_required
def dashboard():
    profile = _get_or_create_profile()

    hoje = datetime.utcnow().date()
    amanha = hoje + timedelta(days=1)

    corridas_hoje = Ride.query.filter(
        Ride.motorista_id == current_user.id,
        Ride.status.in_(['confirmado', 'em_andamento']),
        Ride.agendada_para >= datetime.combine(hoje, time.min),
        Ride.agendada_para < datetime.combine(amanha, time.min)
    ).order_by(Ride.agendada_para).all()

    pendentes = Ride.query.filter(
        Ride.motorista_id == current_user.id,
        Ride.status == 'agendado',
        Ride.aceito_em.is_(None),
        Ride.rejeitado_em.is_(None)
    ).order_by(Ride.agendada_para).all()

    em_andamento = Ride.query.filter(
        Ride.motorista_id == current_user.id,
        Ride.status == 'em_andamento'
    ).first()

    total_concluidas = Ride.query.filter_by(
        motorista_id=current_user.id, status='concluido'
    ).count()

    # Faturamento do mês
    primeiro_dia_mes = datetime(hoje.year, hoje.month, 1)
    faturamento_mes = db.session.query(
        db.func.coalesce(db.func.sum(Payment.valor), 0)
    ).join(Ride, Payment.ride_id == Ride.id).filter(
        Ride.motorista_id == current_user.id,
        Payment.status == 'aprovado',
        Payment.pago_em >= primeiro_dia_mes
    ).scalar()

    return render_template('driver/dashboard.html',
                           profile=profile,
                           corridas_hoje=corridas_hoje,
                           pendentes=pendentes,
                           em_andamento=em_andamento,
                           total_concluidas=total_concluidas,
                           faturamento_mes=float(faturamento_mes or 0))


# ── Minhas Corridas ──────────────────────────────────────────────────────────

@driver_bp.route('/corridas')
@login_required
@motorista_required
def corridas():
    status_filtro = request.args.get('status', 'todos')
    query = Ride.query.filter(Ride.motorista_id == current_user.id)

    if status_filtro != 'todos':
        query = query.filter(Ride.status == status_filtro)

    corridas = query.order_by(Ride.agendada_para.desc()).all()
    return render_template('driver/corridas.html', corridas=corridas, status_filtro=status_filtro)


# ── Detalhe da Corrida ───────────────────────────────────────────────────────

@driver_bp.route('/corrida/<codigo>')
@login_required
@motorista_required
def detalhe_corrida(codigo):
    corrida = Ride.query.filter_by(codigo=codigo, motorista_id=current_user.id).first_or_404()
    pagamentos = corrida.pagamentos.all()
    total_pago = sum(p.valor for p in pagamentos if p.status == 'aprovado')
    return render_template('driver/detalhe_corrida.html',
                           corrida=corrida,
                           pagamentos=pagamentos,
                           total_pago=total_pago)


# ── Aceitar Corrida ──────────────────────────────────────────────────────────

@driver_bp.route('/corrida/<codigo>/aceitar', methods=['POST'])
@login_required
@motorista_required
def aceitar_corrida(codigo):
    corrida = Ride.query.filter_by(codigo=codigo, motorista_id=current_user.id).first_or_404()

    if not corrida.pode_aceitar:
        flash('Esta corrida não pode mais ser aceita.', 'warning')
        return redirect(url_for('driver.detalhe_corrida', codigo=codigo))

    corrida.aceito_em = datetime.utcnow()
    corrida.status = 'confirmado'
    db.session.commit()

    flash('Corrida aceita com sucesso! Comprometa-se com o horário.', 'success')
    return redirect(url_for('driver.detalhe_corrida', codigo=codigo))


# ── Rejeitar Corrida ─────────────────────────────────────────────────────────

@driver_bp.route('/corrida/<codigo>/rejeitar', methods=['POST'])
@login_required
@motorista_required
def rejeitar_corrida(codigo):
    corrida = Ride.query.filter_by(codigo=codigo, motorista_id=current_user.id).first_or_404()

    if not corrida.pode_rejeitar:
        flash('Esta corrida não pode mais ser rejeitada (prazo expirado ou muito próximo do horário).', 'warning')
        return redirect(url_for('driver.detalhe_corrida', codigo=codigo))

    motivo = request.form.get('motivo', '').strip()
    corrida.rejeitado_em = datetime.utcnow()
    corrida.motivo_rejeicao = motivo or 'Sem motivo informado'
    corrida.motorista_id = None  # Libera para outro motorista
    corrida.status = 'agendado'
    db.session.commit()

    flash('Corrida rejeitada. O cliente poderá escolher outro motorista.', 'info')
    return redirect(url_for('driver.corridas'))


# ── Iniciar Corrida ──────────────────────────────────────────────────────────

@driver_bp.route('/corrida/<codigo>/iniciar', methods=['POST'])
@login_required
@motorista_required
def iniciar_corrida(codigo):
    corrida = Ride.query.filter_by(codigo=codigo, motorista_id=current_user.id).first_or_404()

    if not corrida.pode_iniciar:
        flash('Esta corrida não pode ser iniciada agora.', 'warning')
        return redirect(url_for('driver.detalhe_corrida', codigo=codigo))

    corrida.iniciada_pelo_motorista_em = datetime.utcnow()
    corrida.iniciada_em = datetime.utcnow()
    corrida.status = 'em_andamento'

    # Gerar token de tracking
    if not corrida.token_tracking:
        corrida.gerar_token_tracking()

    # Gerar link familiar se não existe
    if not corrida.link_familiar_token:
        corrida.gerar_link_familiar()
        # Link expira 24h após início (ou quando cliente confirma fim)
        corrida.link_familiar_expira_em = datetime.utcnow() + timedelta(hours=24)

    # Se for tour por horas, registrar início real
    if corrida.tour_horas:
        corrida.tour_inicio_real = datetime.utcnow()

    db.session.commit()

    flash('Corrida iniciada! GPS ativado.', 'success')
    return redirect(url_for('driver.mapa_corrida', codigo=codigo))


# ── Finalizar Corrida ────────────────────────────────────────────────────────

@driver_bp.route('/corrida/<codigo>/finalizar', methods=['POST'])
@login_required
@motorista_required
def finalizar_corrida(codigo):
    corrida = Ride.query.filter_by(codigo=codigo, motorista_id=current_user.id).first_or_404()

    if not corrida.pode_finalizar:
        flash('Esta corrida não pode ser finalizada agora.', 'warning')
        return redirect(url_for('driver.detalhe_corrida', codigo=codigo))

    corrida.finalizada_pelo_motorista_em = datetime.utcnow()

    # Se for tour por horas, registrar fim real
    if corrida.tour_horas:
        corrida.tour_fim_real = datetime.utcnow()

    corrida.status = 'concluido'
    corrida.concluida_em = datetime.utcnow()

    db.session.commit()

    # Se tem saldo em aberto, redireciona para tela de cobrança
    if corrida.valor_saldo > 0:
        flash('Corrida finalizada! Registre o pagamento recebido do cliente.', 'success')
        return redirect(url_for('driver.cobrar_corrida', codigo=codigo))

    flash('Corrida finalizada! Pagamento já estava completo.', 'success')
    return redirect(url_for('driver.detalhe_corrida', codigo=codigo))


# ── Cobrança pelo Motorista ─────────────────────────────────────────────────

@driver_bp.route('/corrida/<codigo>/cobrar', methods=['GET', 'POST'])
@login_required
@motorista_required
def cobrar_corrida(codigo):
    corrida = Ride.query.filter_by(codigo=codigo, motorista_id=current_user.id).first_or_404()
    pagamentos = corrida.pagamentos.all()
    total_pago = sum(p.valor for p in pagamentos if p.status == 'aprovado')
    saldo = corrida.valor_saldo

    if request.method == 'POST':
        acao = request.form.get('acao')

        if acao == 'registrar_pagamento':
            metodo = request.form.get('metodo', 'dinheiro')
            valor = request.form.get('valor', type=float) or saldo

            if valor <= 0:
                flash('Valor inválido.', 'danger')
                return redirect(url_for('driver.cobrar_corrida', codigo=codigo))

            if valor > saldo:
                valor = saldo

            # Cancelar pendentes anteriores do mesmo tipo
            Payment.query.filter(
                Payment.ride_id == corrida.id,
                Payment.tipo == 'saldo',
                Payment.status.in_(['pendente', 'aguardando'])
            ).update({'status': 'cancelado'}, synchronize_session=False)

            pagamento = Payment(
                ride_id=corrida.id,
                user_id=corrida.cliente_id,
                tipo='saldo',
                metodo=metodo,
                valor=valor,
                status='aprovado',
                pago_em=datetime.utcnow(),
                registrado_por_motorista=True,
                motorista_registrou_id=current_user.id,
            )
            pagamento.gerar_codigo()
            db.session.add(pagamento)
            db.session.commit()

            flash(f'Pagamento de R$ {valor:.2f} ({Payment.METODO_LABELS.get(metodo, metodo)}) registrado!', 'success')
            return redirect(url_for('driver.cobrar_corrida', codigo=codigo))

        elif acao == 'nao_pagou':
            flash('Cobrança em aberto registrada. O cliente poderá pagar pelo app.', 'warning')
            return redirect(url_for('driver.detalhe_corrida', codigo=codigo))

        elif acao == 'concluir':
            flash('Corrida concluída!', 'success')
            return redirect(url_for('driver.detalhe_corrida', codigo=codigo))

    return render_template('driver/cobrar_corrida.html',
                           corrida=corrida,
                           pagamentos=pagamentos,
                           total_pago=total_pago,
                           saldo=saldo)


# ── Mapa da Corrida (GPS em tempo real) ──────────────────────────────────────

@driver_bp.route('/corrida/<codigo>/mapa')
@login_required
@motorista_required
def mapa_corrida(codigo):
    corrida = Ride.query.filter_by(codigo=codigo, motorista_id=current_user.id).first_or_404()
    if corrida.status not in ('agendado', 'confirmado', 'em_andamento'):
        flash('Mapa disponível apenas para corridas agendadas, confirmadas ou em andamento.', 'info')
        return redirect(url_for('driver.detalhe_corrida', codigo=codigo))

    google_maps_key = current_app.config.get('GOOGLE_MAPS_API_KEY', '')
    link_familiar = None
    if corrida.link_familiar_token:
        base_url = current_app.config.get('SERVER_BASE_URL', request.host_url.rstrip('/'))
        link_familiar = f"{base_url}/tracking/familiar/{corrida.link_familiar_token}"

    return render_template('driver/mapa_corrida.html',
                           corrida=corrida,
                           google_maps_key=google_maps_key,
                           link_familiar=link_familiar)


# ── Atualizar GPS (AJAX) ─────────────────────────────────────────────────────

@driver_bp.route('/corrida/<codigo>/gps', methods=['POST'])
@login_required
@motorista_required
def atualizar_gps(codigo):
    corrida = Ride.query.filter_by(codigo=codigo, motorista_id=current_user.id).first_or_404()
    if corrida.status != 'em_andamento':
        return jsonify({'error': 'Corrida não está em andamento'}), 400

    data = request.get_json(silent=True) or {}
    lat = data.get('lat')
    lng = data.get('lng')
    velocidade = data.get('velocidade')

    if lat and lng:
        corrida.lat_atual = float(lat)
        corrida.lng_atual = float(lng)
        corrida.velocidade_atual = float(velocidade) if velocidade else None
        corrida.ultima_atualizacao_gps = datetime.utcnow()
        db.session.commit()

    return jsonify({'ok': True})


# ── Perfil do Motorista ──────────────────────────────────────────────────────

@driver_bp.route('/perfil', methods=['GET', 'POST'])
@login_required
@motorista_required
def perfil():
    profile = _get_or_create_profile()

    if request.method == 'POST':
        # Dados pessoais (User)
        current_user.nome = request.form.get('nome', current_user.nome).strip()
        current_user.telefone = request.form.get('telefone', current_user.telefone).strip()

        # Foto de perfil
        foto = request.files.get('foto_perfil')
        if foto and foto.filename:
            nome_arquivo = salvar_arquivo(foto, 'profile',
                                          current_app.config['ALLOWED_IMAGE_EXTENSIONS'])
            if nome_arquivo:
                current_user.foto_perfil = nome_arquivo

        # CNH
        profile.cnh_numero = request.form.get('cnh_numero', '').strip()
        profile.cnh_categoria = request.form.get('cnh_categoria', '').strip()
        cnh_val = request.form.get('cnh_validade', '').strip()
        if cnh_val:
            try:
                profile.cnh_validade = datetime.strptime(cnh_val, '%Y-%m-%d').date()
            except ValueError:
                pass

        # Foto CNH
        foto_cnh = request.files.get('cnh_foto')
        if foto_cnh and foto_cnh.filename:
            nome_cnh = salvar_arquivo(foto_cnh, 'profile',
                                       current_app.config['ALLOWED_IMAGE_EXTENSIONS'])
            if nome_cnh:
                profile.cnh_foto = nome_cnh

        # Veículo
        profile.veiculo_marca = request.form.get('veiculo_marca', '').strip()
        profile.veiculo_modelo = request.form.get('veiculo_modelo', '').strip()
        ano = request.form.get('veiculo_ano', '').strip()
        if ano and ano.isdigit():
            profile.veiculo_ano = int(ano)
        profile.veiculo_cor = request.form.get('veiculo_cor', '').strip()
        profile.veiculo_placa = request.form.get('veiculo_placa', '').strip().upper()

        # Foto veículo
        foto_veiculo = request.files.get('veiculo_foto')
        if foto_veiculo and foto_veiculo.filename:
            nome_v = salvar_arquivo(foto_veiculo, 'profile',
                                     current_app.config['ALLOWED_IMAGE_EXTENSIONS'])
            if nome_v:
                profile.veiculo_foto = nome_v

        # Bio
        profile.bio = request.form.get('bio', '').strip()
        exp = request.form.get('experiencia_anos', '0').strip()
        if exp.isdigit():
            profile.experiencia_anos = int(exp)
        profile.idiomas_falados = request.form.get('idiomas_falados', '').strip()
        profile.aceita_freelancer = request.form.get('aceita_freelancer') == 'on'

        # Alterar senha
        senha_atual = request.form.get('senha_atual', '')
        nova_senha = request.form.get('nova_senha', '')
        if senha_atual and nova_senha:
            if not current_user.check_password(senha_atual):
                flash('Senha atual incorreta.', 'danger')
                return render_template('driver/perfil.html', profile=profile)
            if len(nova_senha) < 8:
                flash('Nova senha deve ter ao menos 8 caracteres.', 'danger')
                return render_template('driver/perfil.html', profile=profile)
            current_user.set_password(nova_senha)

        db.session.commit()
        flash('Perfil atualizado com sucesso!', 'success')
        return redirect(url_for('driver.perfil'))

    return render_template('driver/perfil.html', profile=profile)


# ── Disponibilidade ──────────────────────────────────────────────────────────

@driver_bp.route('/disponibilidade', methods=['GET', 'POST'])
@login_required
@motorista_required
def disponibilidade():
    profile = _get_or_create_profile()

    if request.method == 'POST':
        # Toggle online/offline
        if 'toggle_disponivel' in request.form:
            profile.disponivel = not profile.disponivel
            db.session.commit()
            estado = 'online' if profile.disponivel else 'offline'
            flash(f'Você está agora {estado}.', 'success')
            return redirect(url_for('driver.disponibilidade'))

        # Adicionar horário
        dia = request.form.get('dia_semana')
        hora_ini = request.form.get('hora_inicio')
        hora_fim = request.form.get('hora_fim')

        if dia is not None and hora_ini and hora_fim:
            try:
                dia_int = int(dia)
                h_ini = datetime.strptime(hora_ini, '%H:%M').time()
                h_fim = datetime.strptime(hora_fim, '%H:%M').time()

                if h_fim <= h_ini:
                    flash('Hora de fim deve ser após hora de início.', 'danger')
                else:
                    disp = DriverAvailability(
                        driver_profile_id=profile.id,
                        dia_semana=dia_int,
                        hora_inicio=h_ini,
                        hora_fim=h_fim
                    )
                    db.session.add(disp)
                    db.session.commit()
                    flash('Horário adicionado!', 'success')
            except (ValueError, TypeError):
                flash('Dados inválidos.', 'danger')

        return redirect(url_for('driver.disponibilidade'))

    disponibilidades = DriverAvailability.query.filter_by(
        driver_profile_id=profile.id
    ).order_by(DriverAvailability.dia_semana, DriverAvailability.hora_inicio).all()

    return render_template('driver/disponibilidade.html',
                           profile=profile,
                           disponibilidades=disponibilidades,
                           dias_semana=DriverAvailability.DIAS_SEMANA)


@driver_bp.route('/disponibilidade/<int:disp_id>/remover', methods=['POST'])
@login_required
@motorista_required
def remover_disponibilidade(disp_id):
    profile = _get_or_create_profile()
    disp = DriverAvailability.query.filter_by(id=disp_id, driver_profile_id=profile.id).first_or_404()
    db.session.delete(disp)
    db.session.commit()
    flash('Horário removido.', 'success')
    return redirect(url_for('driver.disponibilidade'))


# ── Financeiro do Motorista ──────────────────────────────────────────────────

@driver_bp.route('/financeiro')
@login_required
@motorista_required
def financeiro():
    hoje = datetime.utcnow().date()

    # Corridas concluídas com pagamento
    corridas_pagas = (
        db.session.query(Ride, db.func.coalesce(db.func.sum(Payment.valor), 0).label('total_pago'))
        .outerjoin(Payment, db.and_(Payment.ride_id == Ride.id, Payment.status == 'aprovado'))
        .filter(Ride.motorista_id == current_user.id, Ride.status == 'concluido')
        .group_by(Ride.id)
        .order_by(Ride.concluida_em.desc())
        .limit(50)
        .all()
    )

    # Totais
    total_geral = db.session.query(
        db.func.coalesce(db.func.sum(Payment.valor), 0)
    ).join(Ride, Payment.ride_id == Ride.id).filter(
        Ride.motorista_id == current_user.id,
        Payment.status == 'aprovado'
    ).scalar()

    primeiro_dia_mes = datetime(hoje.year, hoje.month, 1)
    total_mes = db.session.query(
        db.func.coalesce(db.func.sum(Payment.valor), 0)
    ).join(Ride, Payment.ride_id == Ride.id).filter(
        Ride.motorista_id == current_user.id,
        Payment.status == 'aprovado',
        Payment.pago_em >= primeiro_dia_mes
    ).scalar()

    return render_template('driver/financeiro.html',
                           corridas_pagas=corridas_pagas,
                           total_geral=float(total_geral or 0),
                           total_mes=float(total_mes or 0))
