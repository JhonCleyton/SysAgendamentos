from flask import current_app, url_for, render_template
from flask_mail import Message
from app import mail


def _enviar(assunto, destinatario, html_body, txt_body=None, attachments=None):
    remetente = (
        current_app.config.get('MAIL_REMETENTE_NOME', 'Taxi da Balada'),
        current_app.config.get('MAIL_DEFAULT_SENDER', 'noreply@taxidabalada.com.br'),
    )
    msg = Message(
        subject=assunto,
        sender=remetente,
        recipients=[destinatario],
        html=html_body,
        body=txt_body or '',
    )
    for attachment in attachments or []:
        msg.attach(
            attachment['filename'],
            attachment['content_type'],
            attachment['data'],
        )
    mail.send(msg)


def send_verification_email(usuario):
    link = url_for('auth.verificar_email', token=usuario.token_verificacao, _external=True)
    html = render_template('emails/verificacao.html', usuario=usuario, link=link)
    _enviar('Verifique seu e-mail — Taxi da Balada', usuario.email, html)


def send_password_reset_email(usuario):
    link = url_for('auth.redefinir_senha', token=usuario.token_recuperacao, _external=True)
    html = render_template('emails/redefinir_senha.html', usuario=usuario, link=link)
    _enviar('Redefinição de senha — Taxi da Balada', usuario.email, html)


def send_booking_confirmation(usuario, corrida):
    html = render_template('emails/confirmacao_agendamento.html',
                           usuario=usuario, corrida=corrida)
    _enviar(f'Agendamento #{corrida.codigo} confirmado — Taxi da Balada', usuario.email, html)


def send_status_update(usuario, corrida):
    html = render_template('emails/status_corrida.html',
                           usuario=usuario, corrida=corrida)
    _enviar(f'Atualização da corrida #{corrida.codigo} — Taxi da Balada', usuario.email, html)


def send_payment_receipt(usuario, pagamento, corrida):
    html = render_template('emails/recibo_pagamento.html',
                           usuario=usuario, pagamento=pagamento, corrida=corrida)
    _enviar(f'Comprovante de pagamento #{pagamento.codigo} — Taxi da Balada', usuario.email, html)


def send_driver_ride_notification(motorista, corrida):
    html = render_template('emails/notificacao_motorista.html',
                           motorista=motorista, corrida=corrida)
    _enviar(f'Nova corrida atribuída #{corrida.codigo} — Taxi da Balada', motorista.email, html)


def send_welcome_email(usuario):
    nome_empresa = current_app.config.get('NOME_EMPRESA', 'Taxi da Balada')
    link_agendar = url_for('client.agendar', _external=True)
    html = render_template('emails/boas_vindas.html',
                           usuario=usuario, link_agendar=link_agendar)
    _enviar(f'Bem-vindo(a) ao {nome_empresa}!', usuario.email, html)
