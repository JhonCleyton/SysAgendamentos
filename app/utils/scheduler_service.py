"""
Scheduler de lembretes automáticos via WhatsApp.
Roda em background e envia lembretes 24h e 2h antes das corridas agendadas.
"""

import logging
from datetime import datetime, timedelta

logger = logging.getLogger(__name__)

_scheduler = None


def init_scheduler(app):
    """Inicializa o scheduler com o contexto Flask."""
    global _scheduler
    try:
        from apscheduler.schedulers.background import BackgroundScheduler
        from apscheduler.triggers.interval import IntervalTrigger

        _scheduler = BackgroundScheduler(timezone='America/Sao_Paulo')

        # Lembretes a cada 30 minutos
        _scheduler.add_job(
            func=lambda: _executar_lembretes(app),
            trigger=IntervalTrigger(minutes=30),
            id='lembretes_whatsapp',
            name='Lembretes WhatsApp',
            replace_existing=True,
        )

        # Solicitar avaliações a cada hora
        _scheduler.add_job(
            func=lambda: _solicitar_avaliacoes(app),
            trigger=IntervalTrigger(hours=1),
            id='avaliacoes_whatsapp',
            name='Solicitações de Avaliação',
            replace_existing=True,
        )

        _scheduler.start()
        logger.info('[Scheduler] Iniciado com sucesso.')
    except ImportError:
        logger.warning('[Scheduler] APScheduler não instalado. Lembretes automáticos desabilitados.')
    except Exception as e:
        logger.error(f'[Scheduler] Erro ao iniciar: {e}')


def stop_scheduler():
    """Para o scheduler."""
    global _scheduler
    if _scheduler and _scheduler.running:
        _scheduler.shutdown(wait=False)
        logger.info('[Scheduler] Parado.')


def _executar_lembretes(app):
    """Verifica corridas agendadas e envia lembretes."""
    with app.app_context():
        try:
            from app.models.ride import Ride
            from app.utils.whatsapp_service import enviar_lembrete_agendamento, enviar_lembrete_2h

            agora = datetime.utcnow()

            # Corridas nas próximas 23h-25h → lembrete 24h
            janela_24h_inicio = agora + timedelta(hours=23)
            janela_24h_fim = agora + timedelta(hours=25)

            corridas_24h = Ride.query.filter(
                Ride.status.in_(['agendado', 'confirmado']),
                Ride.agendada_para >= janela_24h_inicio,
                Ride.agendada_para <= janela_24h_fim,
                Ride.lembrete_24h_enviado == False,
            ).all()

            for corrida in corridas_24h:
                try:
                    enviar_lembrete_agendamento(corrida)
                    corrida.lembrete_24h_enviado = True
                    logger.info(f'[Scheduler] Lembrete 24h enviado para corrida #{corrida.codigo}')
                except Exception as e:
                    logger.error(f'[Scheduler] Erro lembrete 24h #{corrida.codigo}: {e}')

            # Corridas nas próximas 1h50-2h10 → lembrete 2h
            janela_2h_inicio = agora + timedelta(hours=1, minutes=50)
            janela_2h_fim = agora + timedelta(hours=2, minutes=10)

            corridas_2h = Ride.query.filter(
                Ride.status.in_(['agendado', 'confirmado']),
                Ride.agendada_para >= janela_2h_inicio,
                Ride.agendada_para <= janela_2h_fim,
                Ride.lembrete_2h_enviado == False,
            ).all()

            for corrida in corridas_2h:
                try:
                    enviar_lembrete_2h(corrida)
                    corrida.lembrete_2h_enviado = True
                    logger.info(f'[Scheduler] Lembrete 2h enviado para corrida #{corrida.codigo}')
                except Exception as e:
                    logger.error(f'[Scheduler] Erro lembrete 2h #{corrida.codigo}: {e}')

            from app import db
            db.session.commit()

        except Exception as e:
            logger.error(f'[Scheduler] Erro ao executar lembretes: {e}')


def _solicitar_avaliacoes(app):
    """Solicita avaliação para corridas concluídas há 1-2h sem avaliação."""
    with app.app_context():
        try:
            from app.models.ride import Ride
            from app.utils.whatsapp_service import solicitar_avaliacao

            agora = datetime.utcnow()
            janela_inicio = agora - timedelta(hours=2)
            janela_fim = agora - timedelta(hours=1)

            corridas = Ride.query.filter(
                Ride.status == 'concluido',
                Ride.concluida_em >= janela_inicio,
                Ride.concluida_em <= janela_fim,
                Ride.avaliacao_solicitada == False,
            ).all()

            for corrida in corridas:
                try:
                    solicitar_avaliacao(corrida)
                    corrida.avaliacao_solicitada = True
                    logger.info(f'[Scheduler] Avaliação solicitada para corrida #{corrida.codigo}')
                except Exception as e:
                    logger.error(f'[Scheduler] Erro avaliação #{corrida.codigo}: {e}')

            from app import db
            db.session.commit()

        except Exception as e:
            logger.error(f'[Scheduler] Erro ao solicitar avaliações: {e}')
