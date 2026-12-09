import logging

log = logging.getLogger(__name__)


class NotificationService:
    """Ponto único de notificações; canais reais (email/SMS/push) entram aqui."""

    def pedido_criado(self, pedido_id, usuario_id):
        log.info("Notificar usuário %s: pedido %s criado (email, SMS, push)", usuario_id, pedido_id)

    def status_pedido_alterado(self, pedido_id, status):
        if status == "aprovado":
            log.info("Pedido %s aprovado: preparar envio", pedido_id)
        elif status == "cancelado":
            log.info("Pedido %s cancelado", pedido_id)
