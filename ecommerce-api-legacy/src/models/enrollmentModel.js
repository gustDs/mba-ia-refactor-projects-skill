const { run } = require("../database/query");

class EnrollmentModel {
  constructor(db) {
    this.db = db;
  }

  // Chamar dentro de inTransaction: matrícula, pagamento e auditoria são gravados juntos.
  async createWithPayment({ userId, course, paymentStatus }) {
    const { lastID: enrollmentId } = await run(
      this.db,
      "INSERT INTO enrollments (user_id, course_id) VALUES (?, ?)",
      [userId, course.id],
    );
    await run(this.db, "INSERT INTO payments (enrollment_id, amount, status) VALUES (?, ?, ?)", [
      enrollmentId,
      course.price,
      paymentStatus,
    ]);
    await run(this.db, "INSERT INTO audit_logs (action, created_at) VALUES (?, datetime('now'))", [
      `Checkout curso ${course.id} por ${userId}`,
    ]);
    return enrollmentId;
  }
}

module.exports = { EnrollmentModel };
