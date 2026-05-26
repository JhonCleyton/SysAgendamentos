import secrets
from datetime import datetime, timedelta
from flask import Blueprint, render_template, redirect, url_for, flash, request, session, current_app
from flask_login import login_user, logout_user, login_required, current_user
from app import db
from app.models.user import User
from app.utils.email_service import send_verification_email, send_password_reset_email, send_welcome_email
from app.utils.validators import validar_cpf, validar_telefone

auth_bp = Blueprint('auth', __name__)


@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(_redirecionar_por_role(current_user.role))

    if request.method == 'POST':
        email = request.form.get('email', '').strip().lower()
        senha = request.form.get('senha', '')
        lembrar = request.form.get('lembrar') == 'on'

        usuario = User.query.filter_by(email=email).first()

        if usuario and usuario.ativo and usuario.check_password(senha):
            usuario.ultimo_login = datetime.utcnow()
            db.session.commit()
            login_user(usuario, remember=lembrar)
            session['lang'] = usuario.idioma or 'pt'
            next_page = request.args.get('next')
            flash(f'Bem-vindo(a) de volta, {usuario.nome_curto}!', 'success')
            return redirect(next_page or _redirecionar_por_role(usuario.role))

        flash('E-mail ou senha inválidos.', 'danger')

    return render_template('auth/login.html')


@auth_bp.route('/cadastro', methods=['GET', 'POST'])
def cadastro():
    if current_user.is_authenticated:
        return redirect(url_for('client.dashboard'))

    if request.method == 'POST':
        nome = request.form.get('nome', '').strip()
        email = request.form.get('email', '').strip().lower()
        telefone = request.form.get('telefone', '').strip()
        cpf = request.form.get('cpf', '').strip()
        senha = request.form.get('senha', '')
        confirmar = request.form.get('confirmar_senha', '')
        aceite_termos = request.form.get('aceite_termos') == 'on'

        erros = []
        if not nome or len(nome) < 3:
            erros.append('Nome deve ter ao menos 3 caracteres.')
        if not email:
            erros.append('E-mail é obrigatório.')
        if User.query.filter_by(email=email).first():
            erros.append('Este e-mail já está cadastrado.')
        if not validar_telefone(telefone):
            erros.append('Telefone inválido. Use formato: (11) 99999-9999')
        if cpf and not validar_cpf(cpf):
            erros.append('CPF inválido.')
        if cpf and User.query.filter_by(cpf=cpf).first():
            erros.append('Este CPF já está cadastrado.')
        if len(senha) < 8:
            erros.append('Senha deve ter ao menos 8 caracteres.')
        if senha != confirmar:
            erros.append('As senhas não conferem.')
        if not aceite_termos:
            erros.append('Você deve aceitar os Termos de Uso.')

        if erros:
            for erro in erros:
                flash(erro, 'danger')
            return render_template('auth/cadastro.html')

        token = secrets.token_urlsafe(32)
        usuario = User(
            nome=nome,
            email=email,
            telefone=telefone,
            cpf=cpf or None,
            role='cliente',
            token_verificacao=token,
            idioma=session.get('lang', 'pt'),
        )
        usuario.set_password(senha)
        db.session.add(usuario)
        db.session.commit()

        try:
            send_verification_email(usuario)
        except Exception as e:
            current_app.logger.error(f'Erro ao enviar email de verificacao: {e}')

        try:
            send_welcome_email(usuario)
        except Exception as e:
            current_app.logger.error(f'Erro ao enviar email de boas-vindas: {e}')

        try:
            from app.utils.whatsapp_service import enviar_boas_vindas
            enviar_boas_vindas(usuario)
        except Exception as e:
            current_app.logger.error(f'Erro ao enviar WhatsApp de boas-vindas: {e}')

        flash('Cadastro realizado! Verifique seu e-mail para ativar a conta.', 'success')
        return redirect(url_for('auth.login'))

    return render_template('auth/cadastro.html')


@auth_bp.route('/verificar-email/<token>')
def verificar_email(token):
    usuario = User.query.filter_by(token_verificacao=token).first()
    if usuario:
        usuario.email_verificado = True
        usuario.token_verificacao = None
        db.session.commit()
        flash('E-mail verificado com sucesso! Faça login.', 'success')
    else:
        flash('Token inválido ou expirado.', 'danger')
    return redirect(url_for('auth.login'))


@auth_bp.route('/esqueci-senha', methods=['GET', 'POST'])
def esqueci_senha():
    if request.method == 'POST':
        email = request.form.get('email', '').strip().lower()
        usuario = User.query.filter_by(email=email).first()
        if usuario:
            token = secrets.token_urlsafe(32)
            usuario.token_recuperacao = token
            usuario.token_expiracao = datetime.utcnow() + timedelta(hours=2)
            db.session.commit()
            try:
                send_password_reset_email(usuario)
            except Exception:
                pass
        flash('Se o e-mail existir, você receberá as instruções de recuperação.', 'info')
        return redirect(url_for('auth.login'))
    return render_template('auth/esqueci_senha.html')


@auth_bp.route('/redefinir-senha/<token>', methods=['GET', 'POST'])
def redefinir_senha(token):
    usuario = User.query.filter_by(token_recuperacao=token).first()
    if not usuario or (usuario.token_expiracao and usuario.token_expiracao < datetime.utcnow()):
        flash('Token inválido ou expirado.', 'danger')
        return redirect(url_for('auth.esqueci_senha'))

    if request.method == 'POST':
        senha = request.form.get('senha', '')
        confirmar = request.form.get('confirmar_senha', '')
        if len(senha) < 8:
            flash('Senha deve ter ao menos 8 caracteres.', 'danger')
        elif senha != confirmar:
            flash('As senhas não conferem.', 'danger')
        else:
            usuario.set_password(senha)
            usuario.token_recuperacao = None
            usuario.token_expiracao = None
            db.session.commit()
            flash('Senha redefinida com sucesso! Faça login.', 'success')
            return redirect(url_for('auth.login'))

    return render_template('auth/redefinir_senha.html', token=token)


@auth_bp.route('/logout')
@login_required
def logout():
    logout_user()
    flash('Você saiu do sistema.', 'info')
    return redirect(url_for('main.index'))


def _redirecionar_por_role(role):
    if role == 'admin':
        return url_for('admin.dashboard')
    if role == 'motorista':
        return url_for('driver.dashboard')
    return url_for('client.dashboard')
