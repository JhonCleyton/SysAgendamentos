"""
Templates profissionais de mensagens para WhatsApp e E-mail.
Variáveis suportadas: {nome}, {nome_empresa}, {data}, {hora}, {valor}, {codigo}, {origem}, {destino}, {link}
"""

TEMPLATES = [
    {
        'id': 'boas_vindas',
        'categoria': 'Cadastro',
        'nome': '👋 Boas-vindas ao Sistema',
        'canais': ['whatsapp', 'email'],
        'assunto': 'Bem-vindo(a) à {nome_empresa}!',
        'whatsapp': (
            '👋 Olá, *{nome}*! Seja muito bem-vindo(a) à *{nome_empresa}*! 🎉\n\n'
            'Estamos felizes em tê-lo(a) conosco.\n\n'
            '✅ Sua conta está ativa e pronta para uso.\n\n'
            '🚗 Agende sua primeira corrida agora mesmo!\n\n'
            'Qualquer dúvida, estamos à disposição. 😊'
        ),
        'email': (
            '<h2>Bem-vindo(a) à {nome_empresa}!</h2>'
            '<p>Olá, <strong>{nome}</strong>! Estamos muito felizes em ter você conosco. 🎉</p>'
            '<p>Sua conta está ativa e pronta para uso. Agende sua primeira corrida agora mesmo!</p>'
        ),
    },
    {
        'id': 'lembrete_corrida',
        'categoria': 'Corridas',
        'nome': '🔔 Lembrete de Corrida',
        'canais': ['whatsapp', 'email'],
        'assunto': 'Lembrete: Corrida #{codigo} amanhã — {nome_empresa}',
        'whatsapp': (
            '🔔 *Lembrete de Corrida*\n\n'
            'Olá, *{nome}*!\n\n'
            'Você tem uma corrida agendada:\n\n'
            '📅 *Data:* {data}\n'
            '🕐 *Horário:* {hora}\n'
            '📍 *Origem:* {origem}\n'
            '🏁 *Destino:* {destino}\n\n'
            'Estaremos pontualmente no local combinado. ✅\n\n'
            'Dúvidas? Entre em contato conosco.\n'
            '— *{nome_empresa}* 🚗'
        ),
        'email': (
            '<h2>🔔 Lembrete de Corrida</h2>'
            '<p>Olá, <strong>{nome}</strong>!</p>'
            '<p>Você tem uma corrida agendada para <strong>{data} às {hora}</strong>.</p>'
            '<ul><li><strong>Origem:</strong> {origem}</li>'
            '<li><strong>Destino:</strong> {destino}</li></ul>'
            '<p>Estaremos pontualmente no local combinado. Qualquer dúvida, entre em contato.</p>'
        ),
    },
    {
        'id': 'confirmacao_agendamento',
        'categoria': 'Corridas',
        'nome': '✅ Confirmação de Agendamento',
        'canais': ['whatsapp', 'email'],
        'assunto': 'Corrida #{codigo} confirmada — {nome_empresa}',
        'whatsapp': (
            '✅ *Corrida Confirmada!*\n\n'
            'Olá, *{nome}*! Seu agendamento foi confirmado com sucesso.\n\n'
            '🆔 *Código:* #{codigo}\n'
            '📅 *Data:* {data}\n'
            '🕐 *Horário:* {hora}\n'
            '📍 *Origem:* {origem}\n'
            '🏁 *Destino:* {destino}\n'
            '💰 *Valor:* R$ {valor}\n\n'
            'Estamos à disposição para qualquer dúvida. 😊\n'
            '— *{nome_empresa}* 🚗'
        ),
        'email': (
            '<h2>✅ Agendamento Confirmado!</h2>'
            '<p>Olá, <strong>{nome}</strong>! Seu agendamento foi confirmado.</p>'
            '<table style="border-collapse:collapse;width:100%">'
            '<tr><td style="padding:8px;border:1px solid #ddd"><strong>Código</strong></td><td style="padding:8px;border:1px solid #ddd">#{codigo}</td></tr>'
            '<tr><td style="padding:8px;border:1px solid #ddd"><strong>Data</strong></td><td style="padding:8px;border:1px solid #ddd">{data}</td></tr>'
            '<tr><td style="padding:8px;border:1px solid #ddd"><strong>Horário</strong></td><td style="padding:8px;border:1px solid #ddd">{hora}</td></tr>'
            '<tr><td style="padding:8px;border:1px solid #ddd"><strong>Origem</strong></td><td style="padding:8px;border:1px solid #ddd">{origem}</td></tr>'
            '<tr><td style="padding:8px;border:1px solid #ddd"><strong>Destino</strong></td><td style="padding:8px;border:1px solid #ddd">{destino}</td></tr>'
            '<tr><td style="padding:8px;border:1px solid #ddd"><strong>Valor</strong></td><td style="padding:8px;border:1px solid #ddd">R$ {valor}</td></tr>'
            '</table>'
        ),
    },
    {
        'id': 'motorista_a_caminho',
        'categoria': 'Corridas',
        'nome': '🚗 Motorista a Caminho',
        'canais': ['whatsapp'],
        'assunto': '',
        'whatsapp': (
            '🚗 *Motorista a Caminho!*\n\n'
            'Olá, *{nome}*!\n\n'
            'Seu motorista está a caminho e chegará em breve ao local combinado.\n\n'
            '📍 Fique atento(a) no endereço de embarque.\n\n'
            'Obrigado por escolher a *{nome_empresa}*! 🙏'
        ),
        'email': '',
    },
    {
        'id': 'pagamento_confirmado',
        'categoria': 'Financeiro',
        'nome': '💳 Pagamento Confirmado',
        'canais': ['whatsapp', 'email'],
        'assunto': 'Pagamento confirmado — Corrida #{codigo}',
        'whatsapp': (
            '💳 *Pagamento Confirmado!*\n\n'
            'Olá, *{nome}*!\n\n'
            'Recebemos seu pagamento com sucesso. ✅\n\n'
            '🆔 *Corrida:* #{codigo}\n'
            '💰 *Valor:* R$ {valor}\n'
            '📅 *Data:* {data}\n\n'
            'Obrigado pela confiança na *{nome_empresa}*! 🚗'
        ),
        'email': (
            '<h2>💳 Pagamento Confirmado!</h2>'
            '<p>Olá, <strong>{nome}</strong>! Seu pagamento foi recebido com sucesso.</p>'
            '<ul><li><strong>Corrida:</strong> #{codigo}</li>'
            '<li><strong>Valor:</strong> R$ {valor}</li>'
            '<li><strong>Data:</strong> {data}</li></ul>'
            '<p>Obrigado por escolher a <strong>{nome_empresa}</strong>!</p>'
        ),
    },
    {
        'id': 'pix_instrucoes',
        'categoria': 'Financeiro',
        'nome': '💰 Instruções de Pagamento PIX',
        'canais': ['whatsapp'],
        'assunto': '',
        'whatsapp': (
            '💰 *Pagamento via PIX*\n\n'
            'Olá, *{nome}*!\n\n'
            'Seu agendamento #{codigo} está aguardando pagamento.\n\n'
            '💵 *Valor:* R$ {valor}\n\n'
            '📲 Acesse o link abaixo para pagar via PIX:\n'
            '{link}\n\n'
            '⏱ O link expira em 30 minutos.\n\n'
            'Após o pagamento, você receberá a confirmação automaticamente. ✅\n'
            '— *{nome_empresa}*'
        ),
        'email': '',
    },
    {
        'id': 'avaliacao',
        'categoria': 'Pós-corrida',
        'nome': '⭐ Solicitação de Avaliação',
        'canais': ['whatsapp', 'email'],
        'assunto': 'Como foi sua corrida? Avalie a {nome_empresa}',
        'whatsapp': (
            '⭐ *Sua opinião é muito importante!*\n\n'
            'Olá, *{nome}*!\n\n'
            'Sua corrida *#{codigo}* foi concluída.\n\n'
            'Como foi sua experiência com a *{nome_empresa}*?\n\n'
            '1️⃣ Péssimo\n'
            '2️⃣ Ruim\n'
            '3️⃣ Regular\n'
            '4️⃣ Bom\n'
            '5️⃣ Excelente ⭐\n\n'
            'Responda com o número da sua nota. Obrigado! 🙏'
        ),
        'email': (
            '<h2>⭐ Como foi sua corrida?</h2>'
            '<p>Olá, <strong>{nome}</strong>! Sua corrida #{codigo} foi concluída.</p>'
            '<p>Sua opinião nos ajuda a melhorar nossos serviços. Avalie sua experiência!</p>'
        ),
    },
    {
        'id': 'promocao',
        'categoria': 'Marketing',
        'nome': '🎁 Promoção Especial',
        'canais': ['whatsapp', 'email'],
        'assunto': '🎁 Oferta especial para você — {nome_empresa}',
        'whatsapp': (
            '🎁 *Oferta Especial para Você!*\n\n'
            'Olá, *{nome}*!\n\n'
            'Temos uma novidade incrível esperando por você! 🚀\n\n'
            '{mensagem_personalizada}\n\n'
            'Aproveite e agende agora mesmo! 🚗\n'
            '— *{nome_empresa}*'
        ),
        'email': (
            '<h2>🎁 Oferta Especial para Você!</h2>'
            '<p>Olá, <strong>{nome}</strong>!</p>'
            '<p>{mensagem_personalizada}</p>'
            '<p>Aproveite e agende agora mesmo!</p>'
        ),
    },
    {
        'id': 'cancelamento',
        'categoria': 'Corridas',
        'nome': '❌ Notificação de Cancelamento',
        'canais': ['whatsapp', 'email'],
        'assunto': 'Corrida #{codigo} cancelada — {nome_empresa}',
        'whatsapp': (
            '❌ *Corrida Cancelada*\n\n'
            'Olá, *{nome}*.\n\n'
            'Informamos que sua corrida *#{codigo}* agendada para *{data}* foi cancelada.\n\n'
            '📞 Entre em contato para reagendar ou esclarecer dúvidas.\n\n'
            'Lamentamos qualquer inconveniente.\n'
            '— *{nome_empresa}* 🚗'
        ),
        'email': (
            '<h2>❌ Corrida Cancelada</h2>'
            '<p>Olá, <strong>{nome}</strong>.</p>'
            '<p>Sua corrida <strong>#{codigo}</strong> agendada para <strong>{data}</strong> foi cancelada.</p>'
            '<p>Entre em contato para reagendar. Lamentamos o inconveniente.</p>'
        ),
    },
    {
        'id': 'personalizada',
        'categoria': 'Geral',
        'nome': '✏️ Mensagem Personalizada',
        'canais': ['whatsapp', 'email'],
        'assunto': '{assunto_personalizado}',
        'whatsapp': '{mensagem_personalizada}',
        'email': '<p>{mensagem_personalizada}</p>',
    },
]


def get_template(template_id):
    return next((t for t in TEMPLATES if t['id'] == template_id), None)


def get_templates_by_categoria():
    cats = {}
    for t in TEMPLATES:
        cats.setdefault(t['categoria'], []).append(t)
    return cats


def preencher_variaveis(texto, variaveis: dict):
    if texto is None:
        return ''

    for _ in range(3):
        texto_anterior = texto
        for chave, valor in variaveis.items():
            texto = texto.replace(f'{{{chave}}}', str(valor or ''))
        if texto == texto_anterior:
            break
    return texto
