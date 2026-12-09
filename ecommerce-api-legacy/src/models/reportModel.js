const { all } = require("../database/query");
const { PAYMENT_STATUS } = require("./constants");

const FINANCIAL_REPORT_SQL = `
  SELECT c.id AS course_id, c.title, e.id AS enrollment_id, u.name AS student, p.amount, p.status
  FROM courses c
  LEFT JOIN enrollments e ON e.course_id = c.id
  LEFT JOIN users u ON u.id = e.user_id
  LEFT JOIN payments p ON p.enrollment_id = e.id
  ORDER BY c.id, e.id
`;

class ReportModel {
  constructor(db) {
    this.db = db;
  }

  async financialReport() {
    const courses = new Map();
    for (const row of await all(this.db, FINANCIAL_REPORT_SQL)) {
      if (!courses.has(row.course_id)) {
        courses.set(row.course_id, { course: row.title, revenue: 0, students: [] });
      }
      if (row.enrollment_id === null) continue;

      const courseData = courses.get(row.course_id);
      if (row.status === PAYMENT_STATUS.PAID) courseData.revenue += row.amount;
      courseData.students.push({ student: row.student ?? "Unknown", paid: row.amount ?? 0 });
    }
    return [...courses.values()];
  }
}

module.exports = { ReportModel };
