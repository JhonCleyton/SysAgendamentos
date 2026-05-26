from flask import (Blueprint, render_template, redirect, url_for, flash,
                   request, jsonify, current_app, abort)
from flask_login import login_required, current_user
from app import db
from app.models.ride import Ride
from app.models.payment import Payment
import stripe
import mercadopago

payment_bp = Blueprint('payment', __name__)


def _absolute_url(endpoint, **kwargs):
    """Gera URL absoluta confiável usando SERVER_BASE_URL ou url_for."""
    base = current_app.config.get('SERVER_BASE_URL', '').rstrip('/')
    if base:
        path = url_for(endpoint, **kwargs)
        return f"{base}{path}"
    return url_for(endpoint, _external=True, _scheme='https')

# Blueprint separado para webhook (sem CSRF)
webhook_bp = Blueprint('webhook', __name__)


@webhook_bp.before_request
def webhook_disable_csrf():
    """Desabilita CSRF para todas as rotas do webhook_bp."""
    # Marca a requisição como isenta de CSRF
    request.environ['WTF_CSRF_ENABLED'] = False
    # Define atributo para Flask-WTF saber que está isento
    request.csrf_valid = True
    if hasattr(request, 'csrf_exempt'):
        request.csrf_exempt = True


@payment_bp.route('/checkout/<ride_codigo>')
@login_required
def checkout(ride_codigo):
    corrida = Ride.query.filter_by(codigo=ride_codigo, cliente_id=current_user.id).first_or_404()
    tipo = request.args.get('tipo', 'total')  # entrada | total | saldo

    if tipo == 'entrada':
        valor = corrida.valor_entrada
    elif tipo == 'saldo':
        valor = corrida.valor_saldo
    else:
        valor = corrida.valor_total

    if not valor or valor <= 0:
        flash('Não há valor a pagar para esta corrida.', 'info')
        return redirect(url_for('client.detalhe_corrida', codigo=ride_codigo))

    return render_template('payment/checkout.html',
                           corrida=corrida,
                           valor=valor,
                           tipo=tipo,
                           stripe_key=current_app.config.get('STRIPE_PUBLIC_KEY', ''))


@payment_bp.route('/processar', methods=['POST'])
@login_required
def processar():
    ride_codigo = request.form.get('ride_codigo')
    tipo = request.form.get('tipo', 'total')
    metodo = request.form.get('metodo', 'pix')
    valor = float(request.form.get('valor', 0))

    corrida = Ride.query.filter_by(codigo=ride_codigo, cliente_id=current_user.id).first_or_404()

    # Prevenir pagamento duplo do mesmo tipo
    pagamento_existente = Payment.query.filter_by(
        ride_id=corrida.id,
        tipo=tipo,
        status='aprovado'
    ).first()
    
    if pagamento_existente:
        flash('Este pagamento já foi realizado.', 'warning')
        return redirect(url_for('client.detalhe_corrida', codigo=ride_codigo))

    # Cancelar tentativas anteriores pendentes/aguardando para não acumular no financeiro
    tentativas_antigas = Payment.query.filter(
        Payment.ride_id == corrida.id,
        Payment.tipo == tipo,
        Payment.status.in_(['pendente', 'aguardando'])
    ).all()
    for t in tentativas_antigas:
        t.status = 'cancelado'
    if tentativas_antigas:
        db.session.commit()

    pagamento = Payment(
        ride_id=corrida.id,
        user_id=current_user.id,
        tipo=tipo,
        metodo=metodo,
        valor=valor,
        status='pendente',
    )
    pagamento.gerar_codigo()
    db.session.add(pagamento)
    db.session.commit()

    if metodo == 'pix':
        return redirect(url_for('payment.pix', payment_codigo=pagamento.codigo))
    elif metodo in ('cartao_credito', 'cartao_debito'):
        return redirect(url_for('payment.cartao', payment_codigo=pagamento.codigo))
    else:
        pagamento.status = 'aprovado'
        from datetime import datetime
        pagamento.pago_em = datetime.utcnow()
        db.session.commit()
        _pos_pagamento(pagamento, corrida)
        flash('Pagamento registrado com sucesso!', 'success')
        return redirect(url_for('client.detalhe_corrida', codigo=ride_codigo))


@payment_bp.route('/pix/<payment_codigo>')
@login_required
def pix(payment_codigo):
    pagamento = Payment.query.filter_by(codigo=payment_codigo, user_id=current_user.id).first_or_404()
    
    # Usa Mercado Pago para PIX
    return _pix_mercado_pago(pagamento)


def _pix_nativo(pagamento):
    """Gera QR Code PIX usando configurações do admin (PIX nativo)."""
    # Gera QR Code PIX usando configurações do admin
    from app.models.config import SystemConfig
    pix_chave = SystemConfig.get('pix_chave', '')
    pix_beneficiario = SystemConfig.get('pix_beneficiario', '')
    pix_cidade = SystemConfig.get('pix_cidade', '')
    
    if not pix_chave or not pix_beneficiario:
        flash('Chave PIX ou beneficiário não configurado. Entre em contato com o administrador.', 'danger')
        return redirect(url_for('client.detalhe_corrida', codigo=pagamento.corrida.codigo))
    
    # Gera código PIX Copia e Cola (formato BR Code válido)
    import base64
    import qrcode
    from io import BytesIO
    
    valor_centavos = int(pagamento.valor * 100)
    
    # Payload PIX no formato BR Code (EMVCO)
    # 000201 - Payload Format Indicator
    # 26 - Merchant Account Information
    # 0014 - BR.GOV.BCB.PIX
    # + chave PIX
    # 52040000 - Merchant Category Code
    # 5303986 - Transaction Currency (BRL)
    # 54 + valor - Transaction Amount
    # 5802BR - Country Code
    # 59 + nome - Merchant Name
    # 60 + cidade - Merchant City
    # 62070503*** - Additional Data Field
    # 6304 + CRC16 - CRC
    
    def crc16_ccitt(data):
        crc = 0xFFFF
        for byte in data:
            crc ^= byte
            for _ in range(8):
                if crc & 0x0001:
                    crc = (crc >> 1) ^ 0xA001
                else:
                    crc >>= 1
        return crc
    
    # Constrói payload
    payload = "000201"
    
    # Merchant Account Information (26)
    mai = "0014br.gov.bcb.pix"
    mai += f"{len(pix_chave):02d}{pix_chave}"
    payload += f"26{len(mai):02d}{mai}"
    
    # Merchant Category Code (52)
    payload += "52040000"
    
    # Transaction Currency (53)
    payload += "5303986"
    
    # Transaction Amount (54)
    valor_str = f"{valor_centavos:.0f}"
    payload += f"54{len(valor_str):02d}{valor_str}"
    
    # Country Code (58)
    payload += "5802BR"
    
    # Merchant Name (59)
    nome = pix_beneficiario[:25]
    payload += f"59{len(nome):02d}{nome}"
    
    # Merchant City (60)
    cidade = pix_cidade[:15]
    payload += f"60{len(cidade):02d}{cidade}"
    
    # Additional Data Field (62)
    payload += "62070503***"
    
    # CRC16 (63)
    crc = crc16_ccitt(payload.encode('utf-8'))
    payload += f"6304{crc:04X}"
    
    # Gera QR Code
    qr = qrcode.QRCode(version=1, box_size=10, border=4, error_correction=qrcode.constants.ERROR_CORRECT_L)
    qr.add_data(payload)
    qr.make(fit=True)
    img = qr.make_image(fill_color="black", back_color="white")
    
    buffered = BytesIO()
    img.save(buffered, format="PNG")
    img_str = base64.b64encode(buffered.getvalue()).decode()
    
    # Salva no pagamento
    pagamento.pix_qr_code = img_str
    pagamento.pix_copia_cola = payload
    db.session.commit()

    # Envia PIX copia e cola via WhatsApp
    try:
        from app.utils.whatsapp_service import enviar_pix_copia_cola
        enviar_pix_copia_cola(current_user, pagamento)
    except Exception:
        pass

    return render_template('payment/pix.html', pagamento=pagamento)


def _pix_mercado_pago(pagamento):
    """Gera QR Code PIX usando Mercado Pago."""
    access_token = current_app.config.get('MERCADO_PAGO_ACCESS_TOKEN')
    if not access_token:
        flash('Mercado Pago não configurado. Entre em contato com o administrador.', 'danger')
        return redirect(url_for('client.detalhe_corrida', codigo=pagamento.corrida.codigo))
    
    sdk = mercadopago.SDK(access_token)
    
    # Cria preferência de pagamento PIX
    preference_data = {
        "items": [
            {
                "title": f"Corrida #{pagamento.corrida.codigo}",
                "quantity": 1,
                "currency_id": "BRL",
                "unit_price": float(pagamento.valor)
            }
        ],
        "payment_methods": {
            "excluded_payment_types": [
                {"id": "credit_card"},
                {"id": "debit_card"},
                {"id": "ticket"},
                {"id": "atm"},
                {"id": "prepaid_card"}
            ],
            "default_payment_method_id": "pix"
        },
        "external_reference": pagamento.codigo,
        "auto_return": "approved",
        "notification_url": _absolute_url('webhook.mercado_pago_webhook'),
        "back_urls": {
            "success": _absolute_url('payment.mercado_pago_success', payment_codigo=pagamento.codigo),
            "failure": _absolute_url('payment.mercado_pago_failure', payment_codigo=pagamento.codigo),
            "pending": _absolute_url('payment.mercado_pago_pending', payment_codigo=pagamento.codigo)
        }
    }

    try:
        current_app.logger.info(f'Enviando preference_data: {preference_data}')
        preference_response = sdk.preference().create(preference_data)
        current_app.logger.info(f'Resposta Mercado Pago (PIX): {preference_response}')

        # Verifica se a resposta tem a estrutura esperada
        if 'response' not in preference_response:
            current_app.logger.error(f'Resposta sem "response": {preference_response}')
            flash('Erro ao criar preferência de pagamento. Tente novamente.', 'danger')
            return redirect(url_for('client.detalhe_corrida', codigo=pagamento.corrida.codigo))

        response_data = preference_response['response']
        if 'id' not in response_data:
            current_app.logger.error(f'Resposta sem "id": {response_data}')
            flash('Erro ao criar preferência de pagamento. Tente novamente.', 'danger')
            return redirect(url_for('client.detalhe_corrida', codigo=pagamento.corrida.codigo))

        preference_id = response_data['id']
        init_point = response_data.get('init_point', '')

        # Salva o preference_id no pagamento
        pagamento.mercadopago_preference_id = preference_id
        pagamento.status = 'aguardando'
        db.session.commit()

        # Redireciona para o checkout do Mercado Pago
        if init_point:
            return redirect(init_point)
        return redirect(f"https://www.mercadopago.com.br/checkout/v1/redirect?pref_id={preference_id}")
    except Exception as e:
        current_app.logger.error(f'Erro ao criar pagamento PIX: {str(e)}')
        import traceback
        current_app.logger.error(traceback.format_exc())
        flash(f'Erro ao criar pagamento PIX. Tente novamente.', 'danger')
        return redirect(url_for('client.detalhe_corrida', codigo=pagamento.corrida.codigo))


@payment_bp.route('/cartao/<payment_codigo>')
@login_required
def cartao(payment_codigo):
    pagamento = Payment.query.filter_by(codigo=payment_codigo, user_id=current_user.id).first_or_404()
    
    # Usa Mercado Pago para cartão
    return _cartao_mercado_pago(pagamento)


def _cartao_mercado_pago(pagamento):
    """Gera checkout de cartão usando Mercado Pago."""
    access_token = current_app.config.get('MERCADO_PAGO_ACCESS_TOKEN')
    if not access_token:
        flash('Mercado Pago não configurado. Entre em contato com o administrador.', 'danger')
        return redirect(url_for('client.detalhe_corrida', codigo=pagamento.corrida.codigo))
    
    sdk = mercadopago.SDK(access_token)
    
    # Cria preferência de pagamento cartão
    preference_data = {
        "items": [
            {
                "title": f"Corrida #{pagamento.corrida.codigo}",
                "quantity": 1,
                "currency_id": "BRL",
                "unit_price": float(pagamento.valor)
            }
        ],
        "payment_methods": {
            "excluded_payment_types": [
                {"id": "bank_transfer"},
                {"id": "ticket"},
                {"id": "atm"},
                {"id": "debit_card"},
                {"id": "prepaid_card"}
            ],
            "installments": 12
        },
        "external_reference": pagamento.codigo,
        "auto_return": "approved",
        "notification_url": _absolute_url('webhook.mercado_pago_webhook'),
        "back_urls": {
            "success": _absolute_url('payment.mercado_pago_success', payment_codigo=pagamento.codigo),
            "failure": _absolute_url('payment.mercado_pago_failure', payment_codigo=pagamento.codigo),
            "pending": _absolute_url('payment.mercado_pago_pending', payment_codigo=pagamento.codigo)
        }
    }

    try:
        current_app.logger.info(f'Enviando preference_data: {preference_data}')
        preference_response = sdk.preference().create(preference_data)
        current_app.logger.info(f'Resposta Mercado Pago (cartão): {preference_response}')

        # Verifica se a resposta tem a estrutura esperada
        if 'response' not in preference_response:
            current_app.logger.error(f'Resposta sem "response": {preference_response}')
            flash('Erro ao criar preferência de pagamento. Tente novamente.', 'danger')
            return redirect(url_for('client.detalhe_corrida', codigo=pagamento.corrida.codigo))

        response_data = preference_response['response']
        if 'id' not in response_data:
            current_app.logger.error(f'Resposta sem "id": {response_data}')
            flash('Erro ao criar preferência de pagamento. Tente novamente.', 'danger')
            return redirect(url_for('client.detalhe_corrida', codigo=pagamento.corrida.codigo))

        preference_id = response_data['id']
        init_point = response_data.get('init_point', '')

        # Salva o preference_id no pagamento
        pagamento.mercadopago_preference_id = preference_id
        pagamento.status = 'aguardando'
        db.session.commit()

        # Redireciona para o checkout do Mercado Pago
        if init_point:
            return redirect(init_point)
        return redirect(f"https://www.mercadopago.com.br/checkout/v1/redirect?pref_id={preference_id}")
    except Exception as e:
        current_app.logger.error(f'Erro ao criar pagamento cartão: {str(e)}')
        import traceback
        current_app.logger.error(traceback.format_exc())
        flash(f'Erro ao criar pagamento. Tente novamente.', 'danger')
        return redirect(url_for('client.detalhe_corrida', codigo=pagamento.corrida.codigo))


@payment_bp.route('/verificar/<int:pagamento_id>')
@login_required
def verificar(pagamento_id):
    """Consulta status do pagamento (PIX polling)."""
    pagamento = Payment.query.filter_by(id=pagamento_id, user_id=current_user.id).first_or_404()
    if pagamento.status == 'aprovado':
        return jsonify({
            'pago': True,
            'redirect': url_for('client.detalhe_corrida', codigo=pagamento.corrida.codigo),
        })
    return jsonify({'pago': False})


@payment_bp.route('/webhook/stripe', methods=['POST'])
def stripe_webhook():
    """Webhook Stripe para confirmação automática de pagamentos (incluindo PIX)."""
    import stripe
    payload = request.get_data()
    sig_header = request.headers.get('Stripe-Signature')
    webhook_secret = current_app.config.get('STRIPE_WEBHOOK_SECRET', '')

    try:
        event = stripe.Webhook.construct_event(payload, sig_header, webhook_secret)
    except Exception:
        abort(400)

    if event['type'] == 'payment_intent.succeeded':
        intent = event['data']['object']
        payment_codigo = intent.get('metadata', {}).get('payment_codigo')
        if payment_codigo:
            pagamento = Payment.query.filter_by(codigo=payment_codigo).first()
            if pagamento:
                from datetime import datetime
                pagamento.status = 'aprovado'
                pagamento.pago_em = datetime.utcnow()
                pagamento.stripe_payment_intent = intent['id']
                db.session.commit()
                _pos_pagamento(pagamento, pagamento.corrida)

    return jsonify({'received': True})


@payment_bp.route('/mercadopago/success/<payment_codigo>')
@login_required
def mercado_pago_success(payment_codigo):
    """Callback de sucesso do Mercado Pago."""
    pagamento = Payment.query.filter_by(codigo=payment_codigo, user_id=current_user.id).first_or_404()
    
    # Se já foi aprovado (pelo webhook), só redireciona
    if pagamento.status == 'aprovado':
        flash('Pagamento aprovado com sucesso!', 'success')
        return redirect(url_for('client.detalhe_corrida', codigo=pagamento.corrida.codigo))
    
    # Mercado Pago envia collection_id e collection_status nos query params
    collection_id = request.args.get('collection_id') or request.args.get('payment_id')
    collection_status = request.args.get('collection_status') or request.args.get('status')
    
    current_app.logger.info(f'Success callback - collection_id: {collection_id}, status: {collection_status}, args: {dict(request.args)}')
    
    access_token = current_app.config.get('MERCADO_PAGO_ACCESS_TOKEN')
    sdk = mercadopago.SDK(access_token)
    
    try:
        # Tenta consultar pelo payment_id direto (mais confiável)
        if collection_id and collection_id != 'null':
            payment_response = sdk.payment().get(int(collection_id))
            payment_data = payment_response.get('response', {})
            current_app.logger.info(f'Payment data por ID: status={payment_data.get("status")}')
        else:
            # Fallback: busca por external_reference
            search_response = sdk.payment().search({
                'external_reference': payment_codigo,
                'limit': 1
            })
            results = search_response.get('response', {}).get('results', [])
            payment_data = results[0] if results else {}
            current_app.logger.info(f'Payment data por search: status={payment_data.get("status")}')
        
        if payment_data.get('status') == 'approved':
            from datetime import datetime
            pagamento.status = 'aprovado'
            pagamento.pago_em = datetime.utcnow()
            pagamento.mercadopago_payment_id = str(payment_data.get('id', ''))
            db.session.commit()
            _pos_pagamento(pagamento, pagamento.corrida)
            flash('Pagamento aprovado com sucesso!', 'success')
        elif payment_data.get('status') == 'in_process':
            pagamento.status = 'aguardando'
            pagamento.mercadopago_payment_id = str(payment_data.get('id', ''))
            db.session.commit()
            flash('Pagamento em processamento. Você será notificado quando for confirmado.', 'info')
        elif payment_data.get('status') == 'rejected':
            pagamento.status = 'recusado'
            db.session.commit()
            flash('Pagamento recusado. Tente novamente com outro método.', 'danger')
        else:
            current_app.logger.warning(f'Status inesperado: {payment_data.get("status")}')
            flash('Pagamento em análise. Aguarde a confirmação.', 'info')
    except Exception as e:
        current_app.logger.error(f'Erro ao verificar pagamento: {str(e)}')
        import traceback
        current_app.logger.error(traceback.format_exc())
        flash('Pagamento em processamento. Você será notificado quando for confirmado.', 'info')
    
    return redirect(url_for('client.detalhe_corrida', codigo=pagamento.corrida.codigo))


@payment_bp.route('/mercadopago/failure/<payment_codigo>')
@login_required
def mercado_pago_failure(payment_codigo):
    """Callback de falha do Mercado Pago."""
    pagamento = Payment.query.filter_by(codigo=payment_codigo, user_id=current_user.id).first_or_404()
    pagamento.status = 'recusado'
    db.session.commit()
    flash('Pagamento recusado. Tente novamente com outro método.', 'danger')
    return redirect(url_for('client.detalhe_corrida', codigo=pagamento.corrida.codigo))


@payment_bp.route('/mercadopago/pending/<payment_codigo>')
@login_required
def mercado_pago_pending(payment_codigo):
    """Callback de pendência do Mercado Pago."""
    pagamento = Payment.query.filter_by(codigo=payment_codigo, user_id=current_user.id).first_or_404()
    flash('Pagamento em análise. Aguarde a confirmação.', 'info')
    return redirect(url_for('client.detalhe_corrida', codigo=pagamento.corrida.codigo))


@webhook_bp.route('/pagamento/webhook/mercadopago', methods=['GET', 'POST'])
def mercado_pago_webhook():
    """Webhook Mercado Pago para confirmação automática de pagamentos."""
    try:
        # Log detalhado da requisição para debug
        current_app.logger.info(f'=== WEBHOOK MERCADO PAGO ===')
        current_app.logger.info(f'Method: {request.method}')
        current_app.logger.info(f'Content-Type: {request.content_type}')
        current_app.logger.info(f'Query params: {dict(request.args)}')
        current_app.logger.info(f'Headers: {dict(request.headers)}')
        
        # Mercado Pago envia dados via query parameters E JSON body simultaneamente
        data = {}
        if request.is_json:
            data = request.get_json(silent=True) or {}
            current_app.logger.info(f'JSON body: {data}')
        elif request.form:
            data = dict(request.form)
            current_app.logger.info(f'Form data: {data}')
        elif request.data:
            try:
                import json
                data = json.loads(request.data.decode('utf-8'))
                current_app.logger.info(f'Raw data parsed: {data}')
            except:
                current_app.logger.info(f'Raw data: {request.data}')
        
        # Extrair tipo e payment_id de TODAS as fontes (query params + JSON body)
        # Query params: ?type=payment&data.id=123 ou ?topic=payment&id=123
        # JSON body: {"type": "payment", "data": {"id": "123"}} ou {"topic": "payment", "resource": "123"}
        notification_type = (
            request.args.get('type') or
            request.args.get('topic') or
            data.get('type') or
            data.get('topic')
        )
        
        payment_data_id = (
            request.args.get('data.id') or
            request.args.get('id') or
            (data.get('data', {}).get('id') if isinstance(data.get('data'), dict) else None) or
            data.get('data_id')
        )
        
        # Para merchant_order, o id vem como resource URL ou query param
        if notification_type == 'merchant_order':
            current_app.logger.info(f'Ignorando merchant_order notification')
            return jsonify({'received': True}), 200
        
        current_app.logger.info(f'Notification type: {notification_type}, payment_id: {payment_data_id}')
        
        if notification_type == 'payment' and payment_data_id:
            # Para testes com payment_id falso
            if str(payment_data_id) == '123456':
                return jsonify({'received': True, 'test': True, 'source': 'json_test'}), 200
            
            try:
                access_token = current_app.config.get('MERCADO_PAGO_ACCESS_TOKEN')
                if not access_token:
                    current_app.logger.error('MERCADO_PAGO_ACCESS_TOKEN não configurado')
                    return jsonify({'received': True, 'error': 'Token não configurado'}), 200
                
                sdk = mercadopago.SDK(access_token)
                payment_response = sdk.payment().get(payment_data_id)
                
                current_app.logger.info(f'Payment response status: {payment_response.get("status")}')
                
                payment_info = payment_response.get('response', {})
                
                payment_codigo = payment_info.get('external_reference')
                payment_status = payment_info.get('status')
                
                current_app.logger.info(f'Payment code: {payment_codigo}, status: {payment_status}')
                
                if payment_codigo:
                    pagamento = Payment.query.filter_by(codigo=payment_codigo).first()
                    if pagamento:
                        from datetime import datetime
                        if payment_status == 'approved':
                            if pagamento.status != 'aprovado':
                                pagamento.status = 'aprovado'
                                pagamento.mercadopago_payment_id = str(payment_data_id)
                                pagamento.pago_em = datetime.utcnow()
                                db.session.commit()
                                _pos_pagamento(pagamento, pagamento.corrida)
                                current_app.logger.info(f'Pagamento {payment_codigo} aprovado via webhook')
                            else:
                                current_app.logger.info(f'Pagamento {payment_codigo} já estava aprovado')
                        elif payment_status == 'rejected':
                            pagamento.status = 'recusado'
                            pagamento.mercadopago_payment_id = str(payment_data_id)
                            db.session.commit()
                            current_app.logger.info(f'Pagamento {payment_codigo} recusado via webhook')
                        elif payment_status == 'in_process':
                            pagamento.status = 'aguardando'
                            pagamento.mercadopago_payment_id = str(payment_data_id)
                            db.session.commit()
                            current_app.logger.info(f'Pagamento {payment_codigo} em processamento')
                        else:
                            current_app.logger.info(f'Pagamento {payment_codigo} status: {payment_status}')
                    else:
                        current_app.logger.warning(f'Pagamento com código {payment_codigo} não encontrado')
                else:
                    current_app.logger.warning('external_reference não encontrado no payment_info')
            except Exception as sdk_error:
                current_app.logger.error(f'Erro ao consultar Mercado Pago SDK: {str(sdk_error)}')
                import traceback
                current_app.logger.error(traceback.format_exc())
                return jsonify({'received': True, 'error': str(sdk_error)}), 200
        else:
            current_app.logger.info(f'Webhook ignorado - type: {notification_type}, id: {payment_data_id}')
        
        return jsonify({'received': True}), 200
        
    except Exception as e:
        current_app.logger.error(f'Erro no webhook Mercado Pago: {str(e)}')
        import traceback
        current_app.logger.error(traceback.format_exc())
        # Sempre retorna 200 para evitar re-tentativas do Mercado Pago
        return jsonify({'received': True, 'error': str(e)}), 200


@payment_bp.route('/confirmar-simulado/<payment_codigo>', methods=['POST'])
@login_required
def confirmar_simulado(payment_codigo):
    """Para ambiente de desenvolvimento — simula aprovação de pagamento."""
    pagamento = Payment.query.filter_by(codigo=payment_codigo, user_id=current_user.id).first_or_404()
    if pagamento.status != 'pendente':
        flash('Este pagamento já foi processado.', 'warning')
    else:
        from datetime import datetime
        pagamento.status = 'aprovado'
        pagamento.pago_em = datetime.utcnow()
        db.session.commit()
        _pos_pagamento(pagamento, pagamento.corrida)
        flash('Pagamento confirmado (simulado)!', 'success')
    return redirect(url_for('client.detalhe_corrida', codigo=pagamento.corrida.codigo))


@payment_bp.route('/confirmar-stripe', methods=['POST'])
@login_required
def confirmar_stripe():
    """Confirma pagamento Stripe após sucesso no frontend."""
    payment_codigo = request.form.get('payment_codigo')
    payment_intent_id = request.form.get('payment_intent_id')
    
    pagamento = Payment.query.filter_by(codigo=payment_codigo, user_id=current_user.id).first_or_404()
    
    if pagamento.status == 'aprovado':
        return jsonify({'ok': True, 'already_approved': True})
    
    # Verifica com Stripe se o pagamento foi realmente aprovado
    stripe.api_key = current_app.config.get('STRIPE_SECRET_KEY')
    try:
        intent = stripe.PaymentIntent.retrieve(payment_intent_id)
        if intent.status == 'succeeded':
            from datetime import datetime
            pagamento.status = 'aprovado'
            pagamento.pago_em = datetime.utcnow()
            pagamento.stripe_payment_intent = payment_intent_id
            db.session.commit()
            _pos_pagamento(pagamento, pagamento.corrida)
            return jsonify({'ok': True})
        else:
            return jsonify({'ok': False, 'error': 'Payment not succeeded'})
    except Exception as e:
        return jsonify({'ok': False, 'error': str(e)})


def _pos_pagamento(pagamento, corrida):
    """Executa ações após pagamento confirmado: atualiza status, envia notificações."""
    from app.utils.email_service import send_payment_receipt, send_booking_confirmation, send_driver_ride_notification
    from app.utils.whatsapp_service import enviar_comprovante_whatsapp, notificar_novo_agendamento, notificar_motorista_novo_agendamento

    current_app.logger.info(f'=== PÓS-PAGAMENTO {pagamento.codigo} ===')
    current_app.logger.info(f'Status atual da corrida: {corrida.status}')

    # Atualiza status da corrida após pagamento
    if corrida.status == 'aguardando_pagamento':
        if corrida.motorista_id:
            # Tem motorista atribuído — aguarda aceite do motorista
            corrida.status = 'agendado'
            current_app.logger.info(f'Corrida {corrida.codigo} agendada — aguardando aceite do motorista {corrida.motorista_id}')
        else:
            corrida.status = 'confirmado'
            current_app.logger.info(f'Corrida {corrida.codigo} confirmada após pagamento (sem motorista)')
        try:
            send_booking_confirmation(pagamento.usuario, corrida)
            current_app.logger.info(f'Email de confirmação enviado para {pagamento.usuario.email}')
        except Exception as e:
            current_app.logger.error(f'Erro ao enviar email de confirmação: {e}')
        try:
            notificar_novo_agendamento(corrida)
            current_app.logger.info(f'WhatsApp de novo agendamento enviado')
        except Exception as e:
            current_app.logger.error(f'Erro ao enviar WhatsApp de agendamento: {e}')

        # Notifica motorista atribuído (email + WhatsApp)
        if corrida.motorista_id and corrida.motorista:
            try:
                send_driver_ride_notification(corrida.motorista, corrida)
                current_app.logger.info(f'Email de nova corrida enviado para motorista {corrida.motorista.email}')
            except Exception as e:
                current_app.logger.error(f'Erro ao enviar email para motorista: {e}')
            try:
                notificar_motorista_novo_agendamento(corrida)
                current_app.logger.info(f'WhatsApp de nova corrida enviado para motorista')
            except Exception as e:
                current_app.logger.error(f'Erro ao enviar WhatsApp para motorista: {e}')

    # Envia comprovante de pagamento
    try:
        send_payment_receipt(pagamento.usuario, pagamento, corrida)
        pagamento.comprovante_enviado_email = True
        current_app.logger.info(f'Comprovante de pagamento enviado por email')
    except Exception as e:
        current_app.logger.error(f'Erro ao enviar comprovante por email: {e}')
    try:
        enviar_comprovante_whatsapp(pagamento.usuario, pagamento, corrida)
        pagamento.comprovante_enviado_whatsapp = True
        current_app.logger.info(f'Comprovante de pagamento enviado por WhatsApp')
    except Exception as e:
        current_app.logger.error(f'Erro ao enviar comprovante por WhatsApp: {e}')

    db.session.commit()
    current_app.logger.info(f'=== FIM PÓS-PAGAMENTO ===')
