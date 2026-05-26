import requests as _requests
from flask import current_app, url_for


def _normalizar_numero(para):
    """Normaliza número para formato internacional sem símbolos."""
    numero = para.replace(' ', '').replace('-', '').replace('(', '').replace(')', '').replace('+', '')
    if numero.startswith('whatsapp:'):
        numero = numero.replace('whatsapp:', '').replace('+', '')
    if not numero.startswith('55'):
        numero = f'55{numero}'
    return numero


def _enviar_mensagem(para, mensagem):
    """Envia mensagem WhatsApp via Evolution API. Retorna True se enviado com sucesso."""
    if not para:
        current_app.logger.warning('[WhatsApp] Número de destino vazio.')
        return False

    evolution_url = current_app.config.get('EVOLUTION_API_URL', 'http://localhost:8080')
    evolution_key = current_app.config.get('EVOLUTION_API_KEY', '')
    evolution_instance = current_app.config.get('EVOLUTION_INSTANCE', 'taxidabalada')

    if not evolution_key:
        current_app.logger.warning(f'[WhatsApp] Evolution API não configurada. Msg para {para}: {mensagem[:80]}...')
        return False

    numero = _normalizar_numero(para)
    url = f'{evolution_url}/message/sendText/{evolution_instance}'
    headers = {'apikey': evolution_key, 'Content-Type': 'application/json'}
    payload = {'number': numero, 'text': mensagem}

    try:
        resp = _requests.post(url, json=payload, headers=headers, timeout=10)
        if resp.status_code in (200, 201):
            current_app.logger.info(f'[WhatsApp] Mensagem enviada para {numero}')
            return True
        else:
            current_app.logger.error(f'[WhatsApp] Erro {resp.status_code} ao enviar para {numero}: {resp.text}')
            return False
    except Exception as e:
        current_app.logger.error(f'[WhatsApp] Erro ao enviar para {numero}: {e}')
        return False


def _enviar_imagem(para, image_url, legenda=''):
    """Envia imagem via Evolution API. Retorna True se enviado com sucesso."""
    if not para or not image_url:
        current_app.logger.warning('[WhatsApp] Número ou URL da imagem ausente.')
        return False

    evolution_url = current_app.config.get('EVOLUTION_API_URL', 'http://localhost:8080')
    evolution_key = current_app.config.get('EVOLUTION_API_KEY', '')
    evolution_instance = current_app.config.get('EVOLUTION_INSTANCE', 'taxidabalada')

    if not evolution_key:
        current_app.logger.warning(f'[WhatsApp] Evolution API não configurada. Imagem para {para}: {image_url}')
        return False

    numero = _normalizar_numero(para)
    url = f'{evolution_url}/message/sendMedia/{evolution_instance}'
    headers = {'apikey': evolution_key, 'Content-Type': 'application/json'}
    payload = {
        'number': numero,
        'mediatype': 'image',
        'media': image_url,
        'caption': legenda or ''
    }

    try:
        resp = _requests.post(url, json=payload, headers=headers, timeout=20)
        if resp.status_code in (200, 201):
            current_app.logger.info(f'[WhatsApp] Imagem enviada para {numero}')
            return True
        current_app.logger.error(f'[WhatsApp] Erro {resp.status_code} ao enviar imagem para {numero}: {resp.text}')
        return False
    except Exception as e:
        current_app.logger.error(f'[WhatsApp] Erro ao enviar imagem para {numero}: {e}')
        return False


def _link_tracking(corrida):
    try:
        if corrida.token_tracking:
            return url_for('tracking.acompanhe_me', token=corrida.token_tracking, _external=True)
    except Exception:
        pass
    return ''


def _nome_empresa():
    return current_app.config.get('NOME_EMPRESA', 'Taxi da Balada')


# ── Agendamento ─────────────────────────────────────────────────────────────────

def notificar_novo_agendamento(corrida):
    """Notifica cliente quando agendamento é recebido/confirmado."""
    usuario = corrida.cliente
    if not getattr(usuario, 'push_whatsapp', True):
        return
    data_str = corrida.agendada_para.strftime('%d/%m/%Y às %H:%M') if corrida.agendada_para else 'A combinar'
    msg = (
        f'✅ *{_nome_empresa()}* — Agendamento Confirmado!\n\n'
        f'Olá, *{usuario.nome_curto}*!\n'
        f'Seu agendamento *#{corrida.codigo}* foi recebido e confirmado.\n\n'
        f'📍 *Origem:* {corrida.origem_endereco}\n'
        f'📍 *Destino:* {corrida.destino_endereco}\n'
        f'📅 *Data:* {data_str}\n'
        f'💰 *Valor:* R$ {corrida.valor_total:.2f}\n\n'
        f'Em breve entraremos em contato para confirmar os detalhes.\n'
        f'Dúvidas? Responda esta mensagem! 😊'
    )
    _enviar_mensagem(usuario.telefone, msg)


def notificar_admin_novo_agendamento(corrida):
    """Notifica o administrador quando um novo agendamento é criado."""
    telefone_admin = current_app.config.get('WHATSAPP_DIRETO', '')
    if not telefone_admin:
        return
    data_str = corrida.agendada_para.strftime('%d/%m/%Y às %H:%M') if corrida.agendada_para else 'A combinar'
    msg = (
        f'🔔 *Novo Agendamento Recebido!*\n\n'
        f'📋 Código: *#{corrida.codigo}*\n'
        f'👤 Cliente: {corrida.cliente.nome}\n'
        f'📱 Telefone: {corrida.cliente.telefone}\n'
        f'🚗 Tipo: {corrida.tipo}\n'
        f'📍 Origem: {corrida.origem_endereco}\n'
        f'📍 Destino: {corrida.destino_endereco}\n'
        f'📅 Data: {data_str}\n'
        f'💰 Valor: R$ {corrida.valor_total:.2f}\n\n'
        f'Acesse o painel para confirmar.'
    )
    _enviar_mensagem(telefone_admin, msg)


def notificar_motorista_novo_agendamento(corrida):
    """Notifica motorista atribuído que um novo agendamento foi confirmado (pago)."""
    if not corrida.motorista_id or not corrida.motorista:
        return
    motorista = corrida.motorista
    if not getattr(motorista, 'push_whatsapp', True):
        return
    data_str = corrida.agendada_para.strftime('%d/%m/%Y às %H:%M') if corrida.agendada_para else 'A combinar'
    msg = (
        f'🔔 *{_nome_empresa()}* — Nova Corrida Para Você!\n\n'
        f'Olá, *{motorista.nome_curto}*!\n'
        f'Um cliente confirmou o pagamento e você foi designado para esta corrida:\n\n'
        f'📋 *Código:* #{corrida.codigo}\n'
        f'👤 *Cliente:* {corrida.cliente.nome}\n'
        f'📱 *Telefone:* {corrida.cliente.telefone}\n'
        f'📅 *Data:* {data_str}\n'
        f'📍 *Origem:* {corrida.origem_endereco}\n'
        f'📍 *Destino:* {corrida.destino_endereco}\n'
        f'💰 *Valor:* R$ {corrida.valor_total:.2f}\n\n'
        f'⚠️ *Acesse o painel e aceite a corrida o mais rápido possível!*\n'
        f'Se não puder realizar, rejeite para que outro motorista seja designado.\n\n'
        f'Bom trabalho! 🚗'
    )
    _enviar_mensagem(motorista.telefone, msg)


# ── Status da Corrida ───────────────────────────────────────────────────────────

def notificar_status_corrida(corrida):
    """Notifica cliente sobre mudança de status da corrida."""
    usuario = corrida.cliente
    if not getattr(usuario, 'push_whatsapp', True):
        return

    link = _link_tracking(corrida)
    link_str = f'\n\n🗺️ Acompanhe ao vivo: {link}' if link else ''

    status_msgs = {
        'confirmado': (
            f'✅ *Corrida Confirmada!*\n\n'
            f'Sua corrida *#{corrida.codigo}* foi confirmada!\n'
            f'📅 {corrida.agendada_para.strftime("%d/%m/%Y às %H:%M") if corrida.agendada_para else ""}\n'
            f'📍 {corrida.origem_endereco}\n\n'
            f'Estaremos no local no horário combinado. 🚗'
        ),
        'em_andamento': (
            f'🚗 *Corrida em Andamento!*\n\n'
            f'Sua corrida *#{corrida.codigo}* está em andamento agora!{link_str}'
        ),
        'concluido': (
            f'🏁 *Corrida Concluída!*\n\n'
            f'Obrigado por escolher a *{_nome_empresa()}*, *{usuario.nome_curto}*!\n'
            f'Corrida *#{corrida.codigo}* finalizada com sucesso.\n\n'
            f'⭐ Adoraríamos saber sua opinião! Como foi a experiência?\n'
            f'Responda com uma nota de 1 a 5.'
        ),
        'cancelado': (
            f'❌ *Corrida Cancelada*\n\n'
            f'Sua corrida *#{corrida.codigo}* foi cancelada.\n\n'
            f'Para reagendar ou mais informações, entre em contato conosco.\n'
            f'Pedimos desculpas pelo transtorno. 🙏'
        ),
    }
    msg = status_msgs.get(corrida.status)
    if msg:
        _enviar_mensagem(usuario.telefone, msg)


def notificar_motorista_a_caminho(corrida):
    """Notifica cliente que o motorista está a caminho."""
    usuario = corrida.cliente
    if not getattr(usuario, 'push_whatsapp', True):
        return
    link = _link_tracking(corrida)
    link_str = f'\n🗺️ Acompanhe: {link}' if link else ''
    msg = (
        f'🚖 *Motorista a Caminho!*\n\n'
        f'Olá, *{usuario.nome_curto}*!\n'
        f'O motorista está a caminho para sua corrida *#{corrida.codigo}*.\n'
        f'📍 Ponto de embarque: {corrida.origem_endereco}{link_str}\n\n'
        f'Fique atento! 😊'
    )
    _enviar_mensagem(usuario.telefone, msg)


# ── Lembretes ───────────────────────────────────────────────────────────────────

def enviar_lembrete_agendamento(corrida):
    """Envia lembrete 24h antes da corrida."""
    usuario = corrida.cliente
    if not getattr(usuario, 'push_whatsapp', True):
        return
    data_str = corrida.agendada_para.strftime('%d/%m/%Y às %H:%M') if corrida.agendada_para else ''
    msg = (
        f'⏰ *Lembrete — Corrida Amanhã!*\n\n'
        f'Olá, *{usuario.nome_curto}*!\n'
        f'Sua corrida *#{corrida.codigo}* é amanhã.\n\n'
        f'📅 *Data:* {data_str}\n'
        f'📍 *Origem:* {corrida.origem_endereco}\n'
        f'📍 *Destino:* {corrida.destino_endereco}\n\n'
        f'Precisa alterar algo? Entre em contato agora!\n'
        f'Aguardamos você! 🚗'
    )
    _enviar_mensagem(usuario.telefone, msg)


def enviar_lembrete_2h(corrida):
    """Envia lembrete 2h antes da corrida."""
    usuario = corrida.cliente
    if not getattr(usuario, 'push_whatsapp', True):
        return
    data_str = corrida.agendada_para.strftime('%H:%M') if corrida.agendada_para else ''
    msg = (
        f'⏰ *Corrida em 2 Horas!*\n\n'
        f'Olá, *{usuario.nome_curto}*!\n'
        f'Sua corrida *#{corrida.codigo}* começa às *{data_str}*.\n\n'
        f'📍 Esteja pronto em: {corrida.origem_endereco}\n\n'
        f'Nos vemos em breve! 🚗✨'
    )
    _enviar_mensagem(usuario.telefone, msg)


# ── Pagamento ───────────────────────────────────────────────────────────────────

def enviar_comprovante_whatsapp(usuario, pagamento, corrida):
    """Envia comprovante de pagamento via WhatsApp."""
    if not getattr(usuario, 'push_whatsapp', True):
        return
    from datetime import datetime
    data_str = pagamento.pago_em.strftime('%d/%m/%Y às %H:%M') if pagamento.pago_em else datetime.utcnow().strftime('%d/%m/%Y às %H:%M')
    tipo_label = {'entrada': 'Entrada', 'total': 'Total', 'saldo': 'Saldo'}.get(pagamento.tipo, pagamento.tipo)
    metodo_label = {
        'pix': 'PIX', 'cartao_credito': 'Cartão de Crédito',
        'cartao_debito': 'Cartão de Débito', 'dinheiro': 'Dinheiro'
    }.get(pagamento.metodo, pagamento.metodo)
    msg = (
        f'💳 *Comprovante de Pagamento*\n\n'
        f'✅ Pagamento confirmado!\n\n'
        f'📋 *Código:* {pagamento.codigo}\n'
        f'🚗 *Corrida:* #{corrida.codigo}\n'
        f'💰 *Valor:* R$ {pagamento.valor:.2f}\n'
        f'📌 *Tipo:* {tipo_label}\n'
        f'💳 *Método:* {metodo_label}\n'
        f'📅 *Data:* {data_str}\n\n'
        f'Obrigado pela preferência, *{usuario.nome_curto}*! 🙏\n'
        f'— *{_nome_empresa()}*'
    )
    _enviar_mensagem(usuario.telefone, msg)


def enviar_pix_copia_cola(usuario, pagamento):
    """Envia o código PIX copia e cola via WhatsApp."""
    if not getattr(usuario, 'push_whatsapp', True):
        return
    if not pagamento.pix_copia_cola:
        return
    msg = (
        f'💡 *PIX Copia e Cola*\n\n'
        f'Olá, *{usuario.nome_curto}*!\n'
        f'Seu código PIX para o pagamento da corrida *#{pagamento.corrida.codigo}*:\n\n'
        f'💰 *Valor:* R$ {pagamento.valor:.2f}\n\n'
        f'```{pagamento.pix_copia_cola}```\n\n'
        f'Copie o código acima e cole no seu app bancário.\n'
        f'⏱️ Válido por 30 minutos.'
    )
    _enviar_mensagem(usuario.telefone, msg)


# ── Segurança / Tokens ──────────────────────────────────────────────────────────

def enviar_token_verificacao(usuario, token):
    """Envia token de verificação/confirmação via WhatsApp."""
    msg = (
        f'🔐 *{_nome_empresa()}* — Código de Verificação\n\n'
        f'Seu código de acesso é:\n\n'
        f'*{token}*\n\n'
        f'⏱️ Válido por 10 minutos.\n'
        f'Nunca compartilhe este código com ninguém.'
    )
    _enviar_mensagem(usuario.telefone, msg)


# ── Cancelamento ────────────────────────────────────────────────────────────────

def notificar_cancelamento(corrida, motivo=''):
    """Notifica cliente sobre cancelamento com motivo opcional."""
    usuario = corrida.cliente
    if not getattr(usuario, 'push_whatsapp', True):
        return
    motivo_str = f'\n📝 *Motivo:* {motivo}' if motivo else ''
    msg = (
        f'❌ *Corrida Cancelada*\n\n'
        f'Olá, *{usuario.nome_curto}*.\n'
        f'Infelizmente sua corrida *#{corrida.codigo}* foi cancelada.{motivo_str}\n\n'
        f'Para reagendar ou reembolso, entre em contato.\n'
        f'Pedimos desculpas pelo transtorno. 🙏\n'
        f'— *{_nome_empresa()}*'
    )
    _enviar_mensagem(usuario.telefone, msg)


# ── Avaliação ───────────────────────────────────────────────────────────────────

def solicitar_avaliacao(corrida):
    """Solicita avaliação ao cliente após corrida concluída."""
    usuario = corrida.cliente
    if not getattr(usuario, 'push_whatsapp', True):
        return
    msg = (
        f'⭐ *Como foi sua corrida?*\n\n'
        f'Olá, *{usuario.nome_curto}*!\n'
        f'Sua corrida *#{corrida.codigo}* foi concluída.\n\n'
        f'Sua opinião é muito importante para nós!\n'
        f'Responda com uma nota:\n\n'
        f'1️⃣ Péssimo\n'
        f'2️⃣ Ruim\n'
        f'3️⃣ Regular\n'
        f'4️⃣ Bom\n'
        f'5️⃣ Excelente\n\n'
        f'Obrigado por escolher a *{_nome_empresa()}*! 🚗'
    )
    _enviar_mensagem(usuario.telefone, msg)


def enviar_boas_vindas(usuario):
    """Envia mensagem de boas-vindas ao novo cadastro via WhatsApp."""
    if not getattr(usuario, 'push_whatsapp', True):
        return
    empresa = _nome_empresa()
    msg = (
        f'👋 Olá, *{usuario.nome_curto}*! Bem-vindo(a) à *{empresa}*!\n\n'
        f'Seu cadastro foi realizado com sucesso. 🎉\n\n'
        f'✅ Verifique seu e-mail para ativar sua conta.\n\n'
        f'Após ativar, você poderá:\n'
        f'🚗 Agendar corridas e viagens\n'
        f'📍 Acompanhar em tempo real\n'
        f'💳 Pagar com PIX ou cartão\n\n'
        f'Qualquer dúvida, estamos aqui! 😊'
    )
    _enviar_mensagem(usuario.telefone, msg)
