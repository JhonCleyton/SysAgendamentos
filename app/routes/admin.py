from datetime import datetime, timedelta
from functools import wraps
from flask import (Blueprint, render_template, redirect, url_for, flash,
                   request, jsonify, current_app)
from flask_login import login_required, current_user
from sqlalchemy import func
from app import db
from app.models.user import User
from app.models.ride import Ride
from app.models.payment import Payment
from app.models.service import Service
from app.models.media import MediaItem
from app.models.config import SystemConfig
from app.models.message import MessageLog
from app.models.vehicle_type import VehicleType
from app.models.driver import DriverProfile
from app.models.ticket import Ticket, TicketMessage
from app.utils.helpers import salvar_arquivo

admin_bp = Blueprint('admin', __name__)


def admin_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if not current_user.is_authenticated or not current_user.is_admin:
            flash('Acesso restrito ao administrador.', 'danger')
            return redirect(url_for('main.index'))
        return f(*args, **kwargs)
    return decorated


# ── Dashboard ──────────────────────────────────────────────────────────────────
@admin_bp.route('/dashboard')
@login_required
@admin_required
def dashboard():
    hoje = datetime.utcnow().date()
    inicio_mes = hoje.replace(day=1)

    total_clientes = User.query.filter_by(role='cliente').count()
    total_corridas = Ride.query.count()
    corridas_hoje = Ride.query.filter(func.date(Ride.created_at) == hoje).count()
    em_andamento = Ride.query.filter_by(status='em_andamento').count()

    receita_mes = db.session.query(func.sum(Payment.valor)).filter(
        Payment.status == 'aprovado',
        Payment.pago_em >= inicio_mes
    ).scalar() or 0

    receita_total = db.session.query(func.sum(Payment.valor)).filter(
        Payment.status == 'aprovado'
    ).scalar() or 0

    ultimas_corridas = Ride.query.order_by(Ride.created_at.desc()).limit(10).all()
    ultimos_pagamentos = Payment.query.order_by(Payment.created_at.desc()).limit(8).all()

    # Gráfico corridas por dia (últimos 30 dias)
    dias_30 = datetime.utcnow() - timedelta(days=30)
    corridas_por_dia = db.session.query(
        func.date(Ride.created_at).label('dia'),
        func.count(Ride.id).label('total')
    ).filter(Ride.created_at >= dias_30).group_by(func.date(Ride.created_at)).all()
    corridas_por_dia = [{'dia': str(row.dia), 'total': row.total} for row in corridas_por_dia]

    # Distribuição por tipo
    por_tipo = db.session.query(
        Ride.tipo, func.count(Ride.id)
    ).group_by(Ride.tipo).all()
    por_tipo = [{'tipo': row.tipo, 'total': row[1]} for row in por_tipo]

    return render_template('admin/dashboard.html',
                           total_clientes=total_clientes,
                           total_corridas=total_corridas,
                           corridas_hoje=corridas_hoje,
                           em_andamento=em_andamento,
                           receita_mes=receita_mes,
                           receita_total=receita_total,
                           ultimas_corridas=ultimas_corridas,
                           ultimos_pagamentos=ultimos_pagamentos,
                           corridas_por_dia=corridas_por_dia,
                           por_tipo=por_tipo)


# ── Corridas ───────────────────────────────────────────────────────────────────
@admin_bp.route('/corridas')
@login_required
@admin_required
def corridas():
    page = request.args.get('page', 1, type=int)
    status = request.args.get('status', '')
    tipo = request.args.get('tipo', '')
    busca = request.args.get('busca', '')

    query = Ride.query
    if status:
        query = query.filter_by(status=status)
    if tipo:
        query = query.filter_by(tipo=tipo)
    if busca:
        query = query.outerjoin(User, Ride.cliente_id == User.id).filter(
            db.or_(Ride.codigo.ilike(f'%{busca}%'),
                   User.nome.ilike(f'%{busca}%'),
                   Ride.cliente_nome_avulso.ilike(f'%{busca}%'),
                   Ride.origem_endereco.ilike(f'%{busca}%'),
                   Ride.destino_endereco.ilike(f'%{busca}%'))
        )

    corridas = query.order_by(Ride.created_at.desc()).paginate(page=page, per_page=20)
    return render_template('admin/corridas.html', corridas=corridas,
                           status=status, tipo=tipo, busca=busca)


@admin_bp.route('/corridas/<codigo>')
@login_required
@admin_required
def detalhe_corrida(codigo):
    corrida = Ride.query.filter_by(codigo=codigo).first_or_404()
    pagamentos = Payment.query.filter_by(ride_id=corrida.id).order_by(Payment.created_at.desc()).all()
    return render_template('admin/detalhe_corrida.html', corrida=corrida, pagamentos=pagamentos)


@admin_bp.route('/corridas/<codigo>/status', methods=['POST'])
@login_required
@admin_required
def alterar_status_corrida(codigo):
    corrida = Ride.query.filter_by(codigo=codigo).first_or_404()
    novo_status = request.form.get('status')
    status_validos = ['agendado', 'confirmado', 'em_andamento', 'concluido', 'cancelado']
    if novo_status not in status_validos:
        flash('Status inválido.', 'danger')
        return redirect(url_for('admin.detalhe_corrida', codigo=codigo))

    corrida.status = novo_status
    if novo_status == 'em_andamento' and not corrida.iniciada_em:
        corrida.iniciada_em = datetime.utcnow()
        corrida.gerar_token_tracking()
    if novo_status == 'concluido' and not corrida.concluida_em:
        corrida.concluida_em = datetime.utcnow()
    if novo_status == 'cancelado':
        corrida.cancelado_em = corrida.cancelado_em or datetime.utcnow()
        corrida.cancelado_por = 'admin'
        pagamentos_pendentes = Payment.query.filter(
            Payment.ride_id == corrida.id,
            Payment.status.in_(['pendente', 'aguardando'])
        ).all()
        for pagamento in pagamentos_pendentes:
            pagamento.status = 'cancelado'

    db.session.commit()

    from app.utils.whatsapp_service import notificar_status_corrida
    from app.utils.email_service import send_status_update
    try:
        if corrida.cliente:
            send_status_update(corrida.cliente, corrida)
        notificar_status_corrida(corrida)
    except Exception:
        pass

    flash(f'Status alterado para "{novo_status}".', 'success')
    return redirect(url_for('admin.detalhe_corrida', codigo=codigo))


# ── Agendamento Manual (Admin) ────────────────────────────────────────────────
@admin_bp.route('/corridas/novo', methods=['GET', 'POST'])
@login_required
@admin_required
def novo_agendamento():
    from app.models.driver import DriverProfile
    from app.models.address import Address
    from app.models.fixed_route import FixedRoute

    clientes = User.query.filter_by(role='cliente', ativo=True).order_by(User.nome).all()
    motoristas = DriverProfile.query.join(User).filter(
        User.role == 'motorista', User.ativo == True
    ).all()
    servicos = Service.query.filter_by(ativo=True).order_by(Service.ordem).all()
    veiculos = VehicleType.query.filter_by(ativo=True).order_by(VehicleType.ordem).all()
    rotas_fixas = FixedRoute.query.filter_by(ativo=True).order_by(FixedRoute.ordem).all()
    pct_sazonal = float(SystemConfig.get('percentual_sazonal') or 0)

    if request.method == 'POST':
        import json as _json

        tipo_cliente = request.form.get('tipo_cliente', 'cadastrado')
        cliente_id = request.form.get('cliente_id', type=int)
        cliente_nome_avulso = request.form.get('cliente_nome_avulso', '').strip()
        cliente_telefone_avulso = request.form.get('cliente_telefone_avulso', '').strip()
        motorista_id = request.form.get('motorista_id', type=int)
        fixed_route_id = request.form.get('fixed_route_id', type=int)
        tipo = request.form.get('tipo', 'urbano')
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
        duracao_min = request.form.get('duracao_min', type=int)
        valor_total = request.form.get('valor_total', type=float) or 0
        veiculo_tipo_id = request.form.get('veiculo_tipo_id', type=int)
        tour_horas = request.form.get('tour_horas', type=float)
        status_inicial = request.form.get('status', 'agendado')
        ja_pago = request.form.get('ja_pago') == 'on'

        # Se rota fixa foi selecionada, preenche origem/destino/valor automaticamente
        if fixed_route_id:
            rota = FixedRoute.query.get(fixed_route_id)
            if rota:
                origem = rota.origem
                destino = rota.destino
                valor_total = round(rota.valor * (1 + pct_sazonal / 100), 2)
                distancia_km = 0

        # Waypoints
        waypoints_json = request.form.get('waypoints_json', '').strip()
        waypoints_data = None
        if waypoints_json:
            try:
                waypoints_data = _json.loads(waypoints_json)
            except (ValueError, TypeError):
                waypoints_data = None

        # Validação do cliente: cadastrado OU avulso
        if tipo_cliente == 'avulso':
            cliente_id = None
            if not cliente_nome_avulso:
                flash('Informe o nome do cliente.', 'danger')
                return render_template('admin/form_agendamento.html', clientes=clientes,
                                       motoristas=motoristas, servicos=servicos, veiculos=veiculos, rotas_fixas=rotas_fixas, pct_sazonal=pct_sazonal)
        else:
            cliente_nome_avulso = None
            cliente_telefone_avulso = None
            if not cliente_id:
                flash('Selecione um cliente.', 'danger')
                return render_template('admin/form_agendamento.html', clientes=clientes,
                                       motoristas=motoristas, servicos=servicos, veiculos=veiculos, rotas_fixas=rotas_fixas, pct_sazonal=pct_sazonal)

        if not origem or not destino:
            flash('Informe origem e destino.', 'danger')
            return render_template('admin/form_agendamento.html', clientes=clientes,
                                   motoristas=motoristas, servicos=servicos, veiculos=veiculos, rotas_fixas=rotas_fixas, pct_sazonal=pct_sazonal)

        agendada_para = None
        if data_hora:
            try:
                agendada_para = datetime.strptime(data_hora, '%Y-%m-%dT%H:%M')
            except ValueError:
                flash('Data/hora inválida.', 'danger')
                return render_template('admin/form_agendamento.html', clientes=clientes,
                                       motoristas=motoristas, servicos=servicos, veiculos=veiculos, rotas_fixas=rotas_fixas, pct_sazonal=pct_sazonal)

        if tour_horas and tour_horas > 0:
            duracao_min = int(tour_horas * 60)
        elif not duracao_min and distancia_km > 0:
            duracao_min = max(15, int(distancia_km * 2.5))

        corrida = Ride(
            tipo=tipo,
            cliente_id=cliente_id if cliente_id else None,
            cliente_nome_avulso=cliente_nome_avulso or None,
            cliente_telefone_avulso=cliente_telefone_avulso or None,
            motorista_id=motorista_id if motorista_id else None,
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
            veiculo_tipo_id=veiculo_tipo_id,
            waypoints=_json.dumps(waypoints_data) if waypoints_data else None,
            status=status_inicial,
        )
        corrida.gerar_codigo()

        if tour_horas and tour_horas > 0:
            corrida.tour_horas = tour_horas

        # Prazo de aceite para motorista
        if motorista_id and agendada_para:
            corrida.prazo_aceite = agendada_para - timedelta(hours=48)
            if corrida.prazo_aceite < datetime.utcnow():
                corrida.prazo_aceite = datetime.utcnow() + timedelta(hours=24)

        db.session.add(corrida)
        db.session.flush()

        # Registrar pagamento se já pago
        if ja_pago and valor_total > 0:
            pagamento = Payment(
                user_id=cliente_id or current_user.id,
                ride_id=corrida.id,
                valor=valor_total,
                metodo='manual',
                tipo='total',
                status='aprovado',
                pago_em=datetime.utcnow(),
                registrado_por_motorista=False,
            )
            db.session.add(pagamento)

        db.session.commit()

        flash(f'Agendamento #{corrida.codigo} criado com sucesso pelo admin!', 'success')
        return redirect(url_for('admin.detalhe_corrida', codigo=corrida.codigo))

    return render_template('admin/form_agendamento.html', clientes=clientes,
                           motoristas=motoristas, servicos=servicos, veiculos=veiculos, rotas_fixas=rotas_fixas, pct_sazonal=pct_sazonal)


# ── Clientes ───────────────────────────────────────────────────────────────────
@admin_bp.route('/clientes')
@login_required
@admin_required
def clientes():
    page = request.args.get('page', 1, type=int)
    busca = request.args.get('busca', '')
    query = User.query.filter_by(role='cliente')
    if busca:
        query = query.filter(
            db.or_(User.nome.ilike(f'%{busca}%'),
                   User.email.ilike(f'%{busca}%'),
                   User.telefone.ilike(f'%{busca}%'))
        )
    clientes = query.order_by(User.nome).paginate(page=page, per_page=20)
    return render_template('admin/clientes.html', clientes=clientes, busca=busca)


@admin_bp.route('/clientes/<int:user_id>')
@login_required
@admin_required
def detalhe_cliente(user_id):
    cliente = User.query.filter_by(id=user_id, role='cliente').first_or_404()
    corridas = Ride.query.filter_by(cliente_id=user_id).order_by(Ride.created_at.desc()).limit(20).all()
    total_pago = db.session.query(func.sum(Payment.valor)).filter(
        Payment.user_id == user_id, Payment.status == 'aprovado'
    ).scalar() or 0
    return render_template('admin/detalhe_cliente.html', cliente=cliente,
                           corridas=corridas, total_pago=total_pago)


@admin_bp.route('/clientes/<int:user_id>/toggle-ativo', methods=['POST'])
@login_required
@admin_required
def toggle_cliente_ativo(user_id):
    cliente = User.query.get_or_404(user_id)
    cliente.ativo = not cliente.ativo
    db.session.commit()
    estado = 'ativado' if cliente.ativo else 'desativado'
    flash(f'Cliente {estado} com sucesso.', 'success')
    return redirect(url_for('admin.detalhe_cliente', user_id=user_id))


# ── Financeiro ─────────────────────────────────────────────────────────────────
@admin_bp.route('/financeiro')
@login_required
@admin_required
def financeiro():
    page = request.args.get('page', 1, type=int)
    status = request.args.get('status', '')
    metodo = request.args.get('metodo', '')
    data_inicio = request.args.get('data_inicio', '')
    data_fim = request.args.get('data_fim', '')

    query = Payment.query
    if status:
        query = query.filter_by(status=status)
    if metodo:
        query = query.filter_by(metodo=metodo)
    if data_inicio:
        try:
            query = query.filter(Payment.created_at >= datetime.strptime(data_inicio, '%Y-%m-%d'))
        except ValueError:
            pass
    if data_fim:
        try:
            query = query.filter(Payment.created_at <= datetime.strptime(data_fim, '%Y-%m-%d') + timedelta(days=1))
        except ValueError:
            pass

    pagamentos = query.order_by(Payment.created_at.desc()).paginate(page=page, per_page=20)

    total_aprovado = db.session.query(func.sum(Payment.valor)).filter(
        Payment.status == 'aprovado').scalar() or 0

    # Limpar pagamentos pendentes órfãos (mais de 24h sem resposta)
    limite_orfao = datetime.utcnow() - timedelta(hours=24)
    Payment.query.filter(
        Payment.status == 'pendente',
        Payment.created_at < limite_orfao
    ).update({'status': 'cancelado'}, synchronize_session=False)
    db.session.commit()

    total_pendente = db.session.query(func.sum(Payment.valor)).filter(
        Payment.status.in_(['pendente', 'aguardando'])).scalar() or 0

    return render_template('admin/financeiro.html',
                           pagamentos=pagamentos,
                           total_aprovado=total_aprovado,
                           total_pendente=total_pendente,
                           status=status, metodo=metodo,
                           data_inicio=data_inicio, data_fim=data_fim)


# ── Serviços ───────────────────────────────────────────────────────────────────
@admin_bp.route('/servicos')
@login_required
@admin_required
def servicos():
    lista = Service.query.order_by(Service.ordem, Service.nome).all()
    return render_template('admin/servicos.html', servicos=lista)


@admin_bp.route('/servicos/novo', methods=['GET', 'POST'])
@login_required
@admin_required
def novo_servico():
    if request.method == 'POST':
        servico = Service(
            nome=request.form.get('nome', '').strip(),
            descricao=request.form.get('descricao', '').strip(),
            tipo=request.form.get('tipo', 'urbano'),
            valor_base=float(request.form.get('valor_base', 0)),
            valor_por_km=float(request.form.get('valor_por_km', 0)),
            valor_por_hora=float(request.form.get('valor_por_hora', 0)),
            exige_entrada=request.form.get('exige_entrada') == 'on',
            percentual_entrada=float(request.form.get('percentual_entrada', 30)) / 100,
            exibir_valor=request.form.get('exibir_valor') == 'on',
            icone=request.form.get('icone', 'bi-car-front'),
            ordem=int(request.form.get('ordem', 0)),
            roteiro=request.form.get('roteiro', '').strip(),
            duracao_horas=request.form.get('duracao_horas', type=float),
            ativo=True,
        )
        db.session.add(servico)
        db.session.commit()
        flash('Serviço criado com sucesso!', 'success')
        return redirect(url_for('admin.servicos'))
    return render_template('admin/form_servico.html', servico=None)


@admin_bp.route('/servicos/<int:sid>/editar', methods=['GET', 'POST'])
@login_required
@admin_required
def editar_servico(sid):
    servico = Service.query.get_or_404(sid)
    if request.method == 'POST':
        servico.nome = request.form.get('nome', '').strip()
        servico.descricao = request.form.get('descricao', '').strip()
        servico.tipo = request.form.get('tipo', 'urbano')
        servico.valor_base = float(request.form.get('valor_base', 0))
        servico.valor_por_km = float(request.form.get('valor_por_km', 0))
        servico.valor_por_hora = float(request.form.get('valor_por_hora', 0))
        servico.exige_entrada = request.form.get('exige_entrada') == 'on'
        servico.percentual_entrada = float(request.form.get('percentual_entrada', 30)) / 100
        servico.exibir_valor = request.form.get('exibir_valor') == 'on'
        servico.icone = request.form.get('icone', 'bi-car-front')
        servico.ordem = int(request.form.get('ordem', 0))
        servico.roteiro = request.form.get('roteiro', '').strip()
        servico.duracao_horas = request.form.get('duracao_horas', type=float)
        servico.ativo = request.form.get('ativo') == 'on'
        db.session.commit()
        flash('Serviço atualizado!', 'success')
        return redirect(url_for('admin.servicos'))
    return render_template('admin/form_servico.html', servico=servico)


# ── Mídia / Carrossel ──────────────────────────────────────────────────────────
@admin_bp.route('/midia')
@login_required
@admin_required
def midia():
    items = MediaItem.query.order_by(MediaItem.secao, MediaItem.ordem).all()
    return render_template('admin/midia.html', items=items)


@admin_bp.route('/midia/novo', methods=['GET', 'POST'])
@login_required
@admin_required
def nova_midia():
    if request.method == 'POST':
        tipo = request.form.get('tipo', 'imagem')
        arquivo = None
        arquivo_upload = request.files.get('arquivo')
        if arquivo_upload and arquivo_upload.filename:
            exts = (current_app.config['ALLOWED_IMAGE_EXTENSIONS']
                    if tipo == 'imagem' else current_app.config['ALLOWED_VIDEO_EXTENSIONS'])
            arquivo = salvar_arquivo(arquivo_upload, 'carousel', exts)

        item = MediaItem(
            titulo=request.form.get('titulo', '').strip(),
            descricao=request.form.get('descricao', '').strip(),
            tipo=tipo,
            arquivo=arquivo,
            url_externa=request.form.get('url_externa', '').strip() or None,
            alt_text=request.form.get('alt_text', '').strip(),
            secao=request.form.get('secao', 'carousel'),
            ordem=int(request.form.get('ordem', 0)),
            link_destino=request.form.get('link_destino', '').strip() or None,
            ativo=request.form.get('ativo') == 'on',
        )
        db.session.add(item)
        db.session.commit()
        flash('Mídia adicionada com sucesso!', 'success')
        return redirect(url_for('admin.midia'))
    return render_template('admin/form_midia.html', item=None)


@admin_bp.route('/midia/<int:mid>/editar', methods=['GET', 'POST'])
@login_required
@admin_required
def editar_midia(mid):
    item = MediaItem.query.get_or_404(mid)
    if request.method == 'POST':
        item.titulo = request.form.get('titulo', '').strip()
        item.descricao = request.form.get('descricao', '').strip()
        item.url_externa = request.form.get('url_externa', '').strip() or None
        item.alt_text = request.form.get('alt_text', '').strip()
        item.secao = request.form.get('secao', 'carousel')
        item.ordem = int(request.form.get('ordem', 0))
        item.link_destino = request.form.get('link_destino', '').strip() or None
        item.ativo = request.form.get('ativo') == 'on'

        arquivo_upload = request.files.get('arquivo')
        if arquivo_upload and arquivo_upload.filename:
            exts = (current_app.config['ALLOWED_IMAGE_EXTENSIONS']
                    if item.tipo == 'imagem' else current_app.config['ALLOWED_VIDEO_EXTENSIONS'])
            novo_arquivo = salvar_arquivo(arquivo_upload, 'carousel', exts)
            if novo_arquivo:
                item.arquivo = novo_arquivo

        db.session.commit()
        flash('Mídia atualizada!', 'success')
        return redirect(url_for('admin.midia'))
    return render_template('admin/form_midia.html', item=item)


@admin_bp.route('/midia/<int:mid>/remover', methods=['POST'])
@login_required
@admin_required
def remover_midia(mid):
    item = MediaItem.query.get_or_404(mid)
    db.session.delete(item)
    db.session.commit()
    flash('Mídia removida.', 'info')
    return redirect(url_for('admin.midia'))


# ── Aprovar Pagamento PIX ──────────────────────────────────────────────────────
@admin_bp.route('/pagamento/aprovar/<int:pagamento_id>', methods=['POST'])
@login_required
@admin_required
def aprovar_pagamento(pagamento_id):
    pagamento = Payment.query.get_or_404(pagamento_id)
    if pagamento.status == 'aprovado':
        flash('Pagamento já aprovado.', 'warning')
        return redirect(url_for('admin.financeiro'))
    
    pagamento.status = 'aprovado'
    pagamento.pago_em = datetime.utcnow()
    db.session.commit()
    
    # Enviar confirmação
    from app.routes.payment import _pos_pagamento
    corrida = Ride.query.get(pagamento.ride_id)
    _pos_pagamento(pagamento, corrida)
    
    flash('Pagamento PIX aprovado com sucesso!', 'success')
    return redirect(url_for('admin.financeiro'))


# ── Usuários do Sistema (admin/motorista) ──────────────────────────────────────
@admin_bp.route('/usuarios')
@login_required
@admin_required
def usuarios():
    admins = User.query.filter(User.role.in_(['admin', 'motorista'])).order_by(User.nome).all()
    return render_template('admin/usuarios.html', usuarios=admins)


@admin_bp.route('/usuarios/novo', methods=['GET', 'POST'])
@login_required
@admin_required
def criar_usuario():
    if request.method == 'POST':
        nome = request.form.get('nome', '').strip()
        email = request.form.get('email', '').strip().lower()
        telefone = request.form.get('telefone', '').strip()
        role = request.form.get('role', 'motorista')
        senha = request.form.get('senha', '')
        confirmar = request.form.get('confirmar_senha', '')

        erros = []
        if not nome or len(nome) < 3:
            erros.append('Nome deve ter ao menos 3 caracteres.')
        if not email:
            erros.append('E-mail é obrigatório.')
        if User.query.filter_by(email=email).first():
            erros.append('Este e-mail já está cadastrado.')
        if role not in ('admin', 'motorista'):
            erros.append('Tipo de usuário inválido.')
        if len(senha) < 8:
            erros.append('Senha deve ter ao menos 8 caracteres.')
        if senha != confirmar:
            erros.append('As senhas não conferem.')

        if erros:
            for erro in erros:
                flash(erro, 'danger')
            return render_template('admin/form_usuario.html')

        usuario = User(
            nome=nome, email=email, telefone=telefone or '(00) 00000-0000',
            role=role, ativo=True, email_verificado=True,
        )
        usuario.set_password(senha)
        db.session.add(usuario)
        db.session.commit()
        flash(f'Usuário {nome} ({role}) criado com sucesso!', 'success')
        return redirect(url_for('admin.usuarios'))

    return render_template('admin/form_usuario.html')


@admin_bp.route('/usuarios/<int:user_id>/toggle-ativo', methods=['POST'])
@login_required
@admin_required
def toggle_usuario_ativo(user_id):
    usuario = User.query.get_or_404(user_id)
    if usuario.id == current_user.id:
        flash('Você não pode desativar sua própria conta.', 'danger')
        return redirect(url_for('admin.usuarios'))
    usuario.ativo = not usuario.ativo
    db.session.commit()
    estado = 'ativado' if usuario.ativo else 'desativado'
    flash(f'Usuário {estado} com sucesso.', 'success')
    return redirect(url_for('admin.usuarios'))


@admin_bp.route('/usuarios/<int:user_id>/editar', methods=['GET', 'POST'])
@login_required
@admin_required
def editar_usuario(user_id):
    usuario = User.query.get_or_404(user_id)
    if request.method == 'POST':
        nome = request.form.get('nome', '').strip()
        email = request.form.get('email', '').strip().lower()
        telefone = request.form.get('telefone', '').strip()
        cpf = request.form.get('cpf', '').strip() or None
        role = request.form.get('role', usuario.role)
        ativo = request.form.get('ativo') == 'on'

        erros = []
        if not nome or len(nome) < 3:
            erros.append('Nome deve ter ao menos 3 caracteres.')
        if not email:
            erros.append('E-mail é obrigatório.')
        existing = User.query.filter(User.email == email, User.id != user_id).first()
        if existing:
            erros.append('Este e-mail já está cadastrado para outro usuário.')
        if role not in ('admin', 'motorista', 'cliente'):
            erros.append('Tipo de usuário inválido.')

        if erros:
            for e in erros:
                flash(e, 'danger')
            return render_template('admin/form_usuario.html', usuario=usuario)

        # Proteger próprio admin de se rebaixar
        if usuario.id == current_user.id and role != 'admin' and usuario.role == 'admin':
            flash('Você não pode alterar seu próprio tipo de admin.', 'danger')
            return render_template('admin/form_usuario.html', usuario=usuario)

        usuario.nome = nome
        usuario.email = email
        usuario.telefone = telefone
        usuario.cpf = cpf
        usuario.role = role
        usuario.ativo = ativo
        db.session.commit()
        flash(f'Usuário {nome} atualizado com sucesso!', 'success')
        return redirect(url_for('admin.usuarios'))
    return render_template('admin/form_usuario.html', usuario=usuario)


@admin_bp.route('/usuarios/<int:user_id>/redefinir-senha', methods=['POST'])
@login_required
@admin_required
def redefinir_senha_usuario(user_id):
    usuario = User.query.get_or_404(user_id)
    nova_senha = request.form.get('nova_senha', '')
    if len(nova_senha) < 8:
        flash('Senha deve ter ao menos 8 caracteres.', 'danger')
        return redirect(url_for('admin.usuarios'))
    usuario.set_password(nova_senha)
    db.session.commit()
    flash(f'Senha de {usuario.nome_curto} redefinida com sucesso.', 'success')
    return redirect(url_for('admin.usuarios'))


@admin_bp.route('/usuarios/<int:user_id>/excluir', methods=['POST'])
@login_required
@admin_required
def excluir_usuario(user_id):
    usuario = User.query.get_or_404(user_id)

    if usuario.id == current_user.id:
        flash('Você não pode excluir a si mesmo.', 'danger')
        return redirect(url_for('admin.usuarios'))

    # Verifica vínculos que impedem exclusão
    tem_corridas_cliente = Ride.query.filter_by(cliente_id=usuario.id).first()
    tem_corridas_motorista = Ride.query.filter_by(motorista_id=usuario.id).first()
    if tem_corridas_cliente or tem_corridas_motorista:
        flash('Não é possível excluir usuário com corridas vinculadas.', 'danger')
        return redirect(url_for('admin.usuarios'))

    # Se for motorista, remove perfil primeiro
    if usuario.role == 'motorista':
        dp = DriverProfile.query.filter_by(user_id=usuario.id).first()
        if dp:
            db.session.delete(dp)

    db.session.delete(usuario)
    db.session.commit()
    flash(f'Usuário {usuario.nome} excluído com sucesso.', 'success')
    return redirect(url_for('admin.usuarios'))


# ── Motoristas ─────────────────────────────────────────────────────────────────
@admin_bp.route('/motoristas')
@login_required
@admin_required
def motoristas():
    lista = DriverProfile.query.join(User).filter(
        User.role == 'motorista'
    ).order_by(User.nome).all()
    return render_template('admin/motoristas.html', motoristas=lista)


@admin_bp.route('/motoristas/<int:user_id>/editar', methods=['GET', 'POST'])
@login_required
@admin_required
def editar_motorista(user_id):
    from app.models.driver import DriverProfile
    usuario = User.query.filter_by(id=user_id, role='motorista').first_or_404()
    dp = DriverProfile.query.filter_by(user_id=user_id).first()
    if not dp:
        dp = DriverProfile(user_id=user_id)
        db.session.add(dp)
        db.session.commit()

    if request.method == 'POST':
        # Dados do User
        usuario.nome = request.form.get('nome', '').strip()
        usuario.email = request.form.get('email', '').strip().lower()
        usuario.telefone = request.form.get('telefone', '').strip()
        usuario.cpf = request.form.get('cpf', '').strip() or None
        usuario.ativo = request.form.get('ativo') == 'on'

        # Dados do DriverProfile
        dp.cnh_numero = request.form.get('cnh_numero', '').strip() or None
        dp.cnh_categoria = request.form.get('cnh_categoria', '').strip().upper() or None
        dp.cnh_validade = None
        if request.form.get('cnh_validade'):
            try:
                dp.cnh_validade = datetime.strptime(request.form.get('cnh_validade'), '%Y-%m-%d').date()
            except ValueError:
                pass
        dp.veiculo_marca = request.form.get('veiculo_marca', '').strip() or None
        dp.veiculo_modelo = request.form.get('veiculo_modelo', '').strip() or None
        dp.veiculo_ano = request.form.get('veiculo_ano', type=int)
        dp.veiculo_cor = request.form.get('veiculo_cor', '').strip() or None
        dp.veiculo_placa = request.form.get('veiculo_placa', '').strip().upper() or None
        dp.bio = request.form.get('bio', '').strip() or None
        dp.experiencia_anos = request.form.get('experiencia_anos', type=int) or 0
        dp.idiomas_falados = request.form.get('idiomas_falados', '').strip() or None
        dp.avaliacao_media = float(request.form.get('avaliacao_media', 5.0) or 5.0)
        dp.total_corridas = int(request.form.get('total_corridas', 0) or 0)
        dp.disponivel = request.form.get('disponivel') == 'on'
        dp.aceita_freelancer = request.form.get('aceita_freelancer') == 'on'

        db.session.commit()
        flash(f'Motorista {usuario.nome} atualizado com sucesso!', 'success')
        return redirect(url_for('admin.motoristas'))

    return render_template('admin/form_motorista.html', usuario=usuario, dp=dp)


# ── WhatsApp — Conexão e Gerenciamento ─────────────────────────────────────────
def _evo_req(method, path, json=None):
    """Faz requisição para a Evolution API."""
    import requests as _req
    url = current_app.config.get('EVOLUTION_API_URL', 'http://localhost:8080')
    key = current_app.config.get('EVOLUTION_API_KEY', '')
    headers = {'apikey': key, 'Content-Type': 'application/json'}
    try:
        r = getattr(_req, method)(f'{url}{path}', json=json, headers=headers, timeout=10)
        return r.json(), r.status_code
    except Exception as e:
        return {'error': str(e)}, 500


@admin_bp.route('/whatsapp')
@login_required
@admin_required
def whatsapp_conexao():
    instance = current_app.config.get('EVOLUTION_INSTANCE', 'taxidabalada')
    data, code = _evo_req('get', f'/instance/connectionState/{instance}')
    state = data.get('instance', {}).get('state', 'unknown') if code == 200 else 'error'
    return render_template('admin/whatsapp_conexao.html', state=state, instance=instance)


@admin_bp.route('/whatsapp/api/status')
@login_required
@admin_required
def whatsapp_api_status():
    instance = current_app.config.get('EVOLUTION_INSTANCE', 'taxidabalada')
    data, code = _evo_req('get', f'/instance/connectionState/{instance}')
    state = data.get('instance', {}).get('state', 'unknown') if code == 200 else 'error'
    return jsonify({'state': state, 'raw': data})


@admin_bp.route('/whatsapp/api/qrcode')
@login_required
@admin_required
def whatsapp_api_qrcode():
    instance = current_app.config.get('EVOLUTION_INSTANCE', 'taxidabalada')
    data, code = _evo_req('get', f'/instance/connect/{instance}')
    qr = data.get('base64') or data.get('qrcode', {}).get('base64', '')
    return jsonify({'qr': qr, 'code': code, 'raw': data})


@admin_bp.route('/whatsapp/api/reconectar', methods=['POST'])
@login_required
@admin_required
def whatsapp_reconectar():
    instance = current_app.config.get('EVOLUTION_INSTANCE', 'taxidabalada')
    _evo_req('delete', f'/instance/logout/{instance}')
    import time; time.sleep(1)
    data, code = _evo_req('get', f'/instance/connect/{instance}')
    qr = data.get('base64') or data.get('qrcode', {}).get('base64', '')
    if not qr:
        _evo_req('delete', f'/instance/delete/{instance}')
        time.sleep(1)
        _evo_req('post', '/instance/create', json={
            'instanceName': instance, 'integration': 'WHATSAPP-BAILEYS', 'qrcode': True
        })
        time.sleep(1)
        data, code = _evo_req('get', f'/instance/connect/{instance}')
        qr = data.get('base64') or data.get('qrcode', {}).get('base64', '')
    return jsonify({'qr': qr, 'code': code})


@admin_bp.route('/whatsapp/api/testar', methods=['POST'])
@login_required
@admin_required
def whatsapp_testar():
    from app.utils.whatsapp_service import _enviar_mensagem
    numero = request.json.get('numero', '').strip()
    mensagem = request.json.get('mensagem', '✅ Teste de conexão — Taxi da Balada').strip()
    if not numero:
        return jsonify({'ok': False, 'erro': 'Número não informado'})
    ok = _enviar_mensagem(numero, mensagem)
    return jsonify({'ok': ok})


# ── Central de Mensagens ───────────────────────────────────────────────────────
@admin_bp.route('/mensagens', methods=['GET'])
@login_required
@admin_required
def central_mensagens():
    from app.utils.message_templates import get_templates_by_categoria, TEMPLATES
    clientes = User.query.filter_by(role='cliente', ativo=True).order_by(User.nome).all()
    clientes_recentes = User.query.filter_by(role='cliente', ativo=True).order_by(User.created_at.desc()).limit(8).all()
    historico = MessageLog.query.order_by(MessageLog.enviado_em.desc()).limit(50).all()
    templates_por_cat = get_templates_by_categoria()
    return render_template('admin/central_mensagens.html',
                           clientes=clientes, historico=historico,
                           clientes_recentes=clientes_recentes,
                           templates_por_cat=templates_por_cat, templates=TEMPLATES)


@admin_bp.route('/mensagens/enviar', methods=['POST'])
@login_required
@admin_required
def enviar_mensagem_manual():
    from app.utils.message_templates import get_template, preencher_variaveis
    from app.utils.whatsapp_service import _enviar_mensagem as _wpp, _enviar_imagem as _wpp_img
    from app.utils.email_service import _enviar as _email

    canal = request.form.get('canal', 'whatsapp')
    template_id = request.form.get('template_id', 'personalizada')
    destinatario_tipo = request.form.get('destinatario_tipo', 'individual')
    destinatario_id = request.form.get('destinatario_id', type=int)
    contato_avulso = request.form.get('contato_avulso', '').strip()
    nome_avulso = request.form.get('nome_avulso', 'Cliente').strip()
    corpo_personalizado = request.form.get('corpo', '').strip()
    assunto_personalizado = request.form.get('assunto', '').strip()
    nome_empresa = current_app.config.get('NOME_EMPRESA', 'Taxi da Balada')
    imagem_upload = request.files.get('imagem')
    imagem_nome = None
    imagem_url = None
    anexos_email = []

    if imagem_upload and imagem_upload.filename:
        imagem_nome = salvar_arquivo(imagem_upload, 'mensagens', current_app.config['ALLOWED_IMAGE_EXTENSIONS'])
        if not imagem_nome:
            flash('Formato de imagem inválido. Use PNG, JPG, JPEG, GIF ou WEBP.', 'danger')
            return redirect(url_for('admin.central_mensagens'))
        imagem_url = url_for('static', filename=f'uploads/mensagens/{imagem_nome}', _external=True)
        imagem_upload.stream.seek(0)
        anexos_email.append({
            'filename': imagem_upload.filename,
            'content_type': imagem_upload.mimetype or 'application/octet-stream',
            'data': imagem_upload.read(),
        })

    tmpl = get_template(template_id)

    def _build_variaveis(nome):
        return {
            'nome': nome,
            'nome_empresa': nome_empresa,
            'data': request.form.get('var_data', ''),
            'hora': request.form.get('var_hora', ''),
            'valor': request.form.get('var_valor', ''),
            'codigo': request.form.get('var_codigo', ''),
            'origem': request.form.get('var_origem', ''),
            'destino': request.form.get('var_destino', ''),
            'link': request.form.get('var_link', ''),
            'assunto_personalizado': assunto_personalizado,
            'mensagem_personalizada': corpo_personalizado,
        }

    def _registrar(dest_id, dest_nome, dest_contato, corpo_final, status, erro=None):
        log = MessageLog(
            canal=canal,
            template_nome=tmpl['nome'] if tmpl else 'Personalizada',
            destinatario_id=dest_id,
            destinatario_nome=dest_nome,
            destinatario_contato=dest_contato,
            assunto=assunto_personalizado,
            corpo=corpo_final,
            status=status,
            erro_msg=erro,
            enviado_por_id=current_user.id,
        )
        db.session.add(log)

    def _enviar_para(usuario=None, nome=None, telefone=None, email=None):
        dest_id = usuario.id if usuario else None
        dest_nome = usuario.nome if usuario else nome
        variaveis = _build_variaveis(dest_nome)

        enviados = 0
        erros = []

        if canal in ('whatsapp', 'ambos'):
            contato = usuario.telefone if usuario else telefone
            if tmpl and tmpl['whatsapp']:
                corpo_wpp = preencher_variaveis(tmpl['whatsapp'], variaveis)
            else:
                corpo_wpp = preencher_variaveis(corpo_personalizado, variaveis)
            ok = _wpp_img(contato, imagem_url, corpo_wpp) if imagem_url else _wpp(contato, corpo_wpp)
            status = 'enviado' if ok else 'erro'
            erro = None if ok else 'Falha no envio WhatsApp'
            _registrar(dest_id, dest_nome, contato, corpo_wpp, status, erro)
            if ok:
                enviados += 1
            else:
                erros.append(f'WhatsApp para {dest_nome}')

        if canal in ('email', 'ambos'):
            contato_email = usuario.email if usuario else email
            if tmpl and tmpl.get('email'):
                corpo_html = preencher_variaveis(tmpl['email'], variaveis)
                assunto = preencher_variaveis(tmpl['assunto'], variaveis) if tmpl.get('assunto') else assunto_personalizado
            else:
                corpo_html = f'<p>{preencher_variaveis(corpo_personalizado, variaveis)}</p>'
                assunto = assunto_personalizado or f'Mensagem de {nome_empresa}'
            corpo_email = render_template('emails/mensagem_central.html',
                                          nome=dest_nome,
                                          assunto=assunto,
                                          corpo_html=corpo_html)
            try:
                _email(assunto, contato_email, corpo_email, attachments=anexos_email)
                _registrar(dest_id, dest_nome, contato_email, corpo_html, 'enviado')
                enviados += 1
            except Exception as e:
                _registrar(dest_id, dest_nome, contato_email, corpo_html, 'erro', str(e))
                erros.append(f'E-mail para {dest_nome}')

        return enviados, erros

    total_enviados = 0
    total_erros = []

    if destinatario_tipo == 'todos':
        clientes = User.query.filter_by(role='cliente', ativo=True).all()
        for c in clientes:
            e, er = _enviar_para(usuario=c)
            total_enviados += e
            total_erros.extend(er)
    elif destinatario_tipo == 'individual' and destinatario_id:
        usuario = User.query.get(destinatario_id)
        if usuario:
            e, er = _enviar_para(usuario=usuario)
            total_enviados += e
            total_erros.extend(er)
    elif destinatario_tipo == 'avulso':
        e, er = _enviar_para(nome=nome_avulso, telefone=contato_avulso, email=contato_avulso)
        total_enviados += e
        total_erros.extend(er)

    db.session.commit()

    if total_erros:
        flash(f'Enviado(s) {total_enviados} mensagem(ns). Erros: {", ".join(total_erros)}', 'warning')
    else:
        flash(f'✅ {total_enviados} mensagem(ns) enviada(s) com sucesso!', 'success')

    return redirect(url_for('admin.central_mensagens'))


@admin_bp.route('/mensagens/preview', methods=['POST'])
@login_required
@admin_required
def preview_mensagem():
    from app.utils.message_templates import get_template, preencher_variaveis
    template_id = request.json.get('template_id')
    canal = request.json.get('canal', 'whatsapp')
    variaveis = request.json.get('variaveis', {})
    variaveis['nome_empresa'] = current_app.config.get('NOME_EMPRESA', 'Taxi da Balada')
    tmpl = get_template(template_id)
    if not tmpl:
        return jsonify({'corpo': ''})
    texto = tmpl.get(canal, '') or ''
    return jsonify({'corpo': preencher_variaveis(texto, variaveis),
                    'assunto': preencher_variaveis(tmpl.get('assunto', ''), variaveis)})


# ── Tipos de Veículo ───────────────────────────────────────────────────────────
@admin_bp.route('/veiculos')
@login_required
@admin_required
def veiculos():
    tipos = VehicleType.query.order_by(VehicleType.ordem).all()
    return render_template('admin/veiculos.html', tipos=tipos)


@admin_bp.route('/veiculos/novo', methods=['GET', 'POST'])
@login_required
@admin_required
def novo_veiculo():
    if request.method == 'POST':
        v = VehicleType(
            nome=request.form.get('nome', '').strip(),
            descricao=request.form.get('descricao', '').strip(),
            icone=request.form.get('icone', 'bi-car-front'),
            capacidade_min=int(request.form.get('capacidade_min', 1)),
            capacidade_max=int(request.form.get('capacidade_max', 4)),
            multiplicador=float(request.form.get('multiplicador', 1.0)),
            ordem=int(request.form.get('ordem', 0)),
            ativo=True,
        )
        db.session.add(v)
        db.session.commit()
        flash('Tipo de veículo criado!', 'success')
        return redirect(url_for('admin.veiculos'))
    return render_template('admin/form_veiculo.html', veiculo=None)


@admin_bp.route('/veiculos/<int:vid>/editar', methods=['GET', 'POST'])
@login_required
@admin_required
def editar_veiculo(vid):
    v = VehicleType.query.get_or_404(vid)
    if request.method == 'POST':
        v.nome = request.form.get('nome', '').strip()
        v.descricao = request.form.get('descricao', '').strip()
        v.icone = request.form.get('icone', 'bi-car-front')
        v.capacidade_min = int(request.form.get('capacidade_min', 1))
        v.capacidade_max = int(request.form.get('capacidade_max', 4))
        v.multiplicador = float(request.form.get('multiplicador', 1.0))
        v.ordem = int(request.form.get('ordem', 0))
        v.ativo = request.form.get('ativo') == 'on'
        db.session.commit()
        flash('Veículo atualizado!', 'success')
        return redirect(url_for('admin.veiculos'))
    return render_template('admin/form_veiculo.html', veiculo=v)


@admin_bp.route('/veiculos/<int:vid>/deletar', methods=['POST'])
@login_required
@admin_required
def deletar_veiculo(vid):
    v = VehicleType.query.get_or_404(vid)
    db.session.delete(v)
    db.session.commit()
    flash('Tipo de veículo removido.', 'info')
    return redirect(url_for('admin.veiculos'))


# ── Configurações ──────────────────────────────────────────────────────────────
# ── Suporte / Tickets ─────────────────────────────────────────────────────

@admin_bp.route('/tickets')
@login_required
@admin_required
def tickets_admin():
    status = request.args.get('status', '')
    query = Ticket.query
    if status:
        query = query.filter_by(status=status)
    lista = query.order_by(Ticket.updated_at.desc()).all()
    pendentes = Ticket.query.filter(Ticket.status.in_(['aberto', 'em_andamento'])).count()
    return render_template('admin/tickets.html', tickets=lista,
                           status_filtro=status, pendentes=pendentes)


@admin_bp.route('/tickets/<codigo>', methods=['GET', 'POST'])
@login_required
@admin_required
def ticket_admin(codigo):
    ticket = Ticket.query.filter_by(codigo=codigo).first_or_404()

    if request.method == 'POST':
        action = request.form.get('action')

        if action == 'responder':
            texto = request.form.get('mensagem', '').strip()
            if texto:
                msg = TicketMessage(
                    ticket_id=ticket.id,
                    autor_id=current_user.id,
                    mensagem=texto,
                    is_admin=True,
                )
                ticket.status = 'aguardando_cliente'
                ticket.updated_at = datetime.utcnow()
                db.session.add(msg)
                db.session.commit()
                flash('Resposta enviada!', 'success')

        elif action == 'status':
            novo = request.form.get('status')
            if novo in Ticket.STATUS_LABELS:
                ticket.status = novo
                ticket.updated_at = datetime.utcnow()
                db.session.commit()
                flash('Status atualizado!', 'success')

        return redirect(url_for('admin.ticket_admin', codigo=codigo))

    mensagens = ticket.mensagens.order_by(TicketMessage.created_at).all()
    for m in mensagens:
        if not m.is_admin and not m.lido:
            m.lido = True
    db.session.commit()
    return render_template('admin/ticket_detalhe.html', ticket=ticket, mensagens=mensagens)


# ── Configurações ─────────────────────────────────────────────────────
@admin_bp.route('/configuracoes', methods=['GET', 'POST'])
@login_required
@admin_required
def configuracoes():
    if request.method == 'POST':
        campos = ['nome_empresa', 'slogan', 'telefone_contato', 'email_contato',
                  'cidade_base', 'valor_km_urbano', 'valor_km_viagem',
                  'valor_bandeirada', 'valor_hora_espera', 'percentual_entrada',
                  'whatsapp_direto', 'instagram', 'facebook',
                  'pix_chave', 'pix_beneficiario', 'pix_cidade', 'custodias_disponiveis']
        for campo in campos:
            valor = request.form.get(campo, '').strip()
            if valor:
                if campo == 'percentual_entrada':
                    valor = str(round(float(valor) / 100, 4))
                SystemConfig.set(campo, valor)
        flash('Configurações salvas com sucesso!', 'success')
        return redirect(url_for('admin.configuracoes'))

    configs = {c.chave: c.valor for c in SystemConfig.query.all()}
    return render_template('admin/configuracoes.html', configs=configs)


# ── Relatórios ─────────────────────────────────────────────────────────────────
@admin_bp.route('/relatorios')
@login_required
@admin_required
def relatorios():
    from datetime import date
    hoje = date.today()

    inicio_str = request.args.get('inicio', hoje.replace(day=1).isoformat())
    fim_str = request.args.get('fim', hoje.isoformat())
    try:
        inicio = datetime.strptime(inicio_str, '%Y-%m-%d')
        fim = datetime.strptime(fim_str, '%Y-%m-%d') + timedelta(hours=23, minutes=59)
    except ValueError:
        inicio = datetime.utcnow().replace(day=1)
        fim = datetime.utcnow()

    corridas_periodo = Ride.query.filter(Ride.created_at.between(inicio, fim)).count()
    cancelamentos = Ride.query.filter(
        Ride.status == 'cancelado', Ride.created_at.between(inicio, fim)).count()
    novos_clientes = User.query.filter(
        User.role == 'cliente', User.created_at.between(inicio, fim)).count()
    receita_periodo = db.session.query(func.sum(Payment.valor)).filter(
        Payment.status == 'aprovado', Payment.pago_em.between(inicio, fim)).scalar() or 0

    grafico_dias = db.session.query(
        func.date(Ride.created_at).label('dia'),
        func.count(Ride.id).label('total')
    ).filter(Ride.created_at.between(inicio, fim)).group_by(func.date(Ride.created_at)).all()
    grafico_dias = [(str(r.dia), r.total) for r in grafico_dias]

    grafico_status = db.session.query(
        Ride.status, func.count(Ride.id)
    ).filter(Ride.created_at.between(inicio, fim)).group_by(Ride.status).all()
    grafico_status = [{'status': row.status, 'total': row[1]} for row in grafico_status]

    total_receita_periodo = receita_periodo or 1
    receita_metodos_raw = db.session.query(
        Payment.metodo,
        func.count(Payment.id).label('quantidade'),
        func.sum(Payment.valor).label('total')
    ).filter(
        Payment.status == 'aprovado', Payment.pago_em.between(inicio, fim)
    ).group_by(Payment.metodo).all()

    receita_metodos = [
        {
            'metodo': r.metodo,
            'quantidade': r.quantidade,
            'total': float(r.total or 0),
            'percentual': float(r.total or 0) / total_receita_periodo * 100,
        }
        for r in receita_metodos_raw
    ]

    return render_template('admin/relatorios.html',
                           corridas_periodo=corridas_periodo,
                           cancelamentos=cancelamentos,
                           novos_clientes=novos_clientes,
                           receita_periodo=receita_periodo,
                           grafico_dias=grafico_dias,
                           grafico_status=grafico_status,
                           receita_metodos=receita_metodos,
                           inicio=inicio_str,
                           fim=fim_str)


# ── Documentação do Sistema ────────────────────────────────────────────────────
@admin_bp.route('/documentacao')
@login_required
@admin_required
def documentacao():
    import os
    doc_path = os.path.join(current_app.root_path, '..', 'DOCUMENTACAO.md')
    try:
        with open(os.path.abspath(doc_path), 'r', encoding='utf-8') as f:
            conteudo_md = f.read()
    except FileNotFoundError:
        conteudo_md = '# Documentação não encontrada\n\nO arquivo `DOCUMENTACAO.md` não foi localizado.'
    return render_template('admin/documentacao.html', conteudo_md=conteudo_md)


# ── Rotas Fixas ────────────────────────────────────────────────────────────────
@admin_bp.route('/rotas')
@login_required
@admin_required
def rotas():
    from app.models.fixed_route import FixedRoute
    page = request.args.get('page', 1, type=int)
    busca = request.args.get('busca', '').strip()
    query = FixedRoute.query
    if busca:
        filtro = f'%{busca}%'
        query = query.filter(
            db.or_(FixedRoute.origem.ilike(filtro), FixedRoute.destino.ilike(filtro))
        )
    rotas = query.order_by(FixedRoute.ordem, FixedRoute.origem, FixedRoute.destino).paginate(
        page=page, per_page=20, error_out=False)
    return render_template('admin/rotas.html', rotas=rotas, busca=busca)


@admin_bp.route('/rotas/nova', methods=['GET', 'POST'])
@login_required
@admin_required
def nova_rota():
    from app.models.fixed_route import FixedRoute
    if request.method == 'POST':
        origem = request.form.get('origem', '').strip()
        destino = request.form.get('destino', '').strip()
        valor = request.form.get('valor', type=float)
        ordem = request.form.get('ordem', type=int) or 0
        if not origem or not destino or valor is None or valor < 0:
            flash('Preencha origem, destino e valor válido.', 'danger')
            return render_template('admin/form_rota.html')
        rota = FixedRoute(origem=origem, destino=destino, valor=valor, ordem=ordem, ativo=True)
        db.session.add(rota)
        db.session.commit()
        flash('Rota fixa criada com sucesso.', 'success')
        return redirect(url_for('admin.rotas'))
    return render_template('admin/form_rota.html')


@admin_bp.route('/rotas/<int:id>/editar', methods=['GET', 'POST'])
@login_required
@admin_required
def editar_rota(id):
    from app.models.fixed_route import FixedRoute
    rota = FixedRoute.query.get_or_404(id)
    if request.method == 'POST':
        rota.origem = request.form.get('origem', '').strip()
        rota.destino = request.form.get('destino', '').strip()
        rota.valor = request.form.get('valor', type=float)
        rota.ordem = request.form.get('ordem', type=int) or 0
        rota.ativo = request.form.get('ativo') == 'on'
        if not rota.origem or not rota.destino or rota.valor is None or rota.valor < 0:
            flash('Preencha origem, destino e valor válido.', 'danger')
            return render_template('admin/form_rota.html', rota=rota)
        db.session.commit()
        flash('Rota fixa atualizada com sucesso.', 'success')
        return redirect(url_for('admin.rotas'))
    return render_template('admin/form_rota.html', rota=rota)


@admin_bp.route('/rotas/<int:id>/excluir', methods=['POST'])
@login_required
@admin_required
def excluir_rota(id):
    from app.models.fixed_route import FixedRoute
    rota = FixedRoute.query.get_or_404(id)
    db.session.delete(rota)
    db.session.commit()
    flash('Rota fixa removida.', 'success')
    return redirect(url_for('admin.rotas'))
