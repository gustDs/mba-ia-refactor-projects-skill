const logger = require("../logger");
const { PAYMENT_STATUS, APPROVED_CARD_PREFIX } = require("../models/constants");

const maskCard = (card) => `**** ${card.slice(-4)}`;

class PaymentService {
  // Gateway simulado; a integração real entra aqui.
  charge(card, amount) {
    logger.info(`Processando pagamento de ${amount} no cartão ${maskCard(card)}`);
    return card.startsWith(APPROVED_CARD_PREFIX) ? PAYMENT_STATUS.PAID : PAYMENT_STATUS.DENIED;
  }
}

module.exports = { PaymentService };
