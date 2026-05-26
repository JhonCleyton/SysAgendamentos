"""Comandos CLI para manutenção e preparação para entrega."""
import click
from flask.cli import with_appcontext
from app import db
from app.models.user import User
from app.models.ride import Ride
from app.models.payment import Payment
from app.models.message import MessageLog
from app.models.ticket import Ticket, TicketMessage
from app.models.address import Address
from app.models.driver import DriverProfile


@click.command('reset-dados-teste')
@click.option('--confirm', is_flag=True, help='Confirma a operação destrutiva.')
@click.option('--incluir-motoristas', is_flag=True, help='Também apaga motoristas cadastrados (usados em testes).')
@with_appcontext
def reset_dados_teste(confirm, incluir_motoristas):
    """Limpa todos os dados de teste (corridas, pagamentos, mensagens,
    tickets, clientes) mantendo configs, serviços e veículos."""
    if not confirm:
        click.echo("ATENÇÃO: esta operação apaga dados permanentemente.")
        click.echo("Execute novamente com --confirm para prosseguir.")
        click.echo("")
        click.echo("Será apagado: corridas, pagamentos, tickets, mensagens,")
        click.echo("              endereços de clientes e usuários do tipo 'cliente'.")
        if incluir_motoristas:
            click.echo("              MOTORISTAS e seus perfis também serão apagados.")
        click.echo("Será mantido:  configs, serviços, tipos de veículo, admins")
        if not incluir_motoristas:
            click.echo("              e motoristas (use --incluir-motoristas para apagar).")
        return

    # Ordem importa por causa de FKs
    # 1. Mensagens ligadas a tickets/rides
    click.echo("Apagando MessageLog...")
    db.session.query(MessageLog).delete(synchronize_session=False)

    # 2. Tickets e mensagens de ticket
    click.echo("Apagando TicketMessage...")
    db.session.query(TicketMessage).delete(synchronize_session=False)
    click.echo("Apagando Ticket...")
    db.session.query(Ticket).delete(synchronize_session=False)

    # 3. Pagamentos
    click.echo("Apagando Payment...")
    db.session.query(Payment).delete(synchronize_session=False)

    # 4. Corridas
    click.echo("Apagando Ride...")
    db.session.query(Ride).delete(synchronize_session=False)

    # 5. Endereços de clientes
    click.echo("Apagando Address (clientes)...")
    db.session.query(Address).delete(synchronize_session=False)

    count_motoristas = 0
    if incluir_motoristas:
        # Apaga perfis dos motoristas antes dos usuários (FK)
        click.echo("Apagando DriverProfile (motoristas)...")
        db.session.query(DriverProfile).delete(synchronize_session=False)
        # Apaga motoristas
        click.echo("Apagando Users (role='motorista')...")
        q_motoristas = User.query.filter_by(role='motorista')
        count_motoristas = q_motoristas.count()
        q_motoristas.delete(synchronize_session=False)
    else:
        # Apenas reseta contadores dos motoristas
        click.echo("Resetando total_corridas dos motoristas...")
        db.session.query(DriverProfile).update({
            DriverProfile.total_corridas: 0,
            DriverProfile.avaliacao_media: 5.0,
        }, synchronize_session=False)

    # 6. Usuários tipo cliente
    click.echo("Apagando Users (role='cliente')...")
    q_clientes = User.query.filter_by(role='cliente')
    count_clientes = q_clientes.count()
    q_clientes.delete(synchronize_session=False)

    db.session.commit()

    click.echo("")
    msg = f"✅ Limpeza concluída. {count_clientes} clientes removidos."
    if incluir_motoristas:
        msg += f" {count_motoristas} motoristas removidos."
    click.echo(msg)
    click.echo("O sistema está pronto para entrega.")


@click.command('reset-total-corridas')
@click.option('--confirm', is_flag=True, help='Confirma a operação.')
@with_appcontext
def reset_total_corridas(confirm):
    """Recalcula total_corridas de todos os motoristas baseado nas corridas existentes."""
    if not confirm:
        click.echo("Execute novamente com --confirm para recalcular.")
        return

    motoristas = DriverProfile.query.all()
    for dp in motoristas:
        total = Ride.query.filter_by(motorista_id=dp.user_id).count()
        dp.total_corridas = total
        click.echo(f"  Motorista {dp.user.nome if dp.user else dp.user_id}: {total} corridas")

    db.session.commit()
    click.echo(f"✅ Total de corridas recalculado para {len(motoristas)} motoristas.")
