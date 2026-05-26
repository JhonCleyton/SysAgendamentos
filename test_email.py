import os
from dotenv import load_dotenv

load_dotenv()

from app import create_app, mail
from flask_mail import Message

app = create_app()

with app.app_context():
    destino = input('Email de destino: ').strip()
    if not destino:
        print('❌ Email inválido!')
        exit(1)
    
    msg = Message(
        subject='Teste de Email — Taxi da Balada',
        sender=os.environ.get('MAIL_REMETENTE_NOME', 'Taxi da Balada'),
        recipients=[destino],
        html='<h1>Teste bem-sucedido!</h1><p>Se você recebeu este email, a configuração está correta.</p>',
    )
    try:
        mail.send(msg)
        print(f'✅ Email enviado para {destino} com sucesso!')
    except Exception as e:
        print(f'❌ Erro ao enviar email: {e}')
