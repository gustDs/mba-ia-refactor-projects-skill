const { inTransaction } = require("../database/query");
const { PAYMENT_STATUS } = require("../models/constants");
const { AuthError, NotFoundError, ValidationError } = require("../models/errors");

const isNonEmptyString = (value) => typeof value === "string" && value.trim() !== "";

// Campos públicos do contrato: usr, eml, pwd, c_id, card.
function parseCheckoutInput(body) {
  const { usr: name, eml: email, pwd: password, c_id: rawCourseId, card } = body ?? {};
  const courseId = Number(rawCourseId);
  const valid =
    [name, email, password, card].every(isNonEmptyString) &&
    rawCourseId !== "" && rawCourseId !== null && Number.isInteger(courseId) && courseId > 0;
  if (!valid) throw new ValidationError("Bad Request");
  return { name, email, password, courseId, card };
}

class CheckoutService {
  constructor({ db, userModel, courseModel, enrollmentModel, paymentService }) {
    Object.assign(this, { db, userModel, courseModel, enrollmentModel, paymentService });
  }

  async checkout(body) {
    const input = parseCheckoutInput(body);

    const course = await this.courseModel.findActiveById(input.courseId);
    if (!course) throw new NotFoundError("Curso não encontrado");

    const existingUser = await this.userModel.findByEmail(input.email);
    if (existingUser && !this.userModel.checkPassword(existingUser, input.password)) {
      throw new AuthError("Credenciais inválidas");
    }

    // Pagamento decidido antes de qualquer escrita: recusado não deixa conta nem matrícula.
    const paymentStatus = this.paymentService.charge(input.card, course.price);
    if (paymentStatus !== PAYMENT_STATUS.PAID) throw new ValidationError("Pagamento recusado");

    return inTransaction(this.db, async () => {
      const userId = existingUser ? existingUser.id : await this.userModel.create(input);
      return this.enrollmentModel.createWithPayment({ userId, course, paymentStatus });
    });
  }
}

module.exports = { CheckoutService };
