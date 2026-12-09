const { get } = require("../database/query");

class CourseModel {
  constructor(db) {
    this.db = db;
  }

  findActiveById(courseId) {
    return get(this.db, "SELECT * FROM courses WHERE id = ? AND active = 1", [courseId]);
  }
}

module.exports = { CourseModel };
