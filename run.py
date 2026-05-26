import os
from app import create_app, socketio, db
from app.models import User, Ride, Service, Payment, Address, MediaItem, SystemConfig

app = create_app(os.getenv('FLASK_ENV', 'development'))


@app.shell_context_processor
def make_shell_context():
    return {
        'db': db,
        'User': User,
        'Ride': Ride,
        'Service': Service,
        'Payment': Payment,
        'Address': Address,
        'MediaItem': MediaItem,
        'SystemConfig': SystemConfig,
    }


@app.cli.command('init-db')
def init_db():
    """Inicializa o banco de dados e cria o admin padrão."""
    from app.utils.seeders import seed_database
    db.create_all()
    seed_database()
    print('✅ Banco de dados inicializado com sucesso!')


@app.cli.command('create-admin')
def create_admin():
    """Cria um usuário administrador."""
    import getpass
    nome = input('Nome completo: ')
    email = input('Email: ')
    telefone = input('Telefone (com DDD): ')
    senha = getpass.getpass('Senha: ')
    confirmar = getpass.getpass('Confirmar senha: ')
    if senha != confirmar:
        print('❌ Senhas não conferem!')
        return
    from app.utils.seeders import criar_admin
    criar_admin(nome, email, telefone, senha)
    print(f'✅ Admin {email} criado com sucesso!')


@app.cli.command('update-company-name')
def update_company_name():
    """Atualiza o nome da empresa no banco de dados."""
    novo_nome = input('Novo nome da empresa (ex: Taxi da Balada): ').strip()
    if not novo_nome:
        print('❌ Nome inválido!')
        return
    cfg = SystemConfig.query.filter_by(chave='nome_empresa').first()
    if cfg:
        cfg.valor = novo_nome
        db.session.commit()
        print(f'✅ Nome da empresa atualizado para: {novo_nome}')
    else:
        print('⚠️ Configuração não encontrada. Executando seed...')
        from app.utils.seeders import seed_database
        seed_database()
        print('✅ Seed executado.')


@app.cli.command('test-email')
def test_email():
    """Envia um email de teste para verificar configuração."""
    import getpass
    destino = input('Email de destino: ').strip()
    if not destino:
        print('❌ Email inválido!')
        return
    from flask_mail import Message
    from app import mail
    msg = Message(
        subject='Teste de Email — Taxi da Balada',
        sender=app.config['MAIL_REMETENTE_NOME'],
        recipients=[destino],
        html='<h1>Teste bem-sucedido!</h1><p>Se você recebeu este email, a configuração está correta.</p>',
    )
    try:
        mail.send(msg)
        print(f'✅ Email enviado para {destino} com sucesso!')
    except Exception as e:
        print(f'❌ Erro ao enviar email: {e}')


@app.cli.command('fix-cancelled-ride-payments')
def fix_cancelled_ride_payments():
    """Cancela pagamentos pendentes de corridas já canceladas."""
    pagamentos = (Payment.query
                  .join(Ride, Payment.ride_id == Ride.id)
                  .filter(
                      Ride.status == 'cancelado',
                      Payment.status.in_(['pendente', 'aguardando'])
                  )
                  .all())

    if not pagamentos:
        print('✅ Nenhum pagamento pendente encontrado para corridas canceladas.')
        return

    for pagamento in pagamentos:
        pagamento.status = 'cancelado'

    db.session.commit()
    print(f'✅ {len(pagamentos)} pagamento(s) atualizados para cancelado.')


if __name__ == '__main__':
    socketio.run(
        app,
        host='0.0.0.0',
        port=int(os.environ.get('PORT', 7777)),
        debug=app.config['DEBUG'],
        use_reloader=app.config['DEBUG'],
        allow_unsafe_werkzeug=True,
    )
