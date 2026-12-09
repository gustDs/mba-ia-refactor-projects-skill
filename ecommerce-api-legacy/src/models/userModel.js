const crypto = require("node:crypto");
const { get, run, inTransaction } = require("../database/query");
const { NotFoundError } = require("./errors");

const KEY_LENGTH = 64;

function hashPassword(raw) {
  const salt = crypto.randomBytes(16).toString("hex");
  const hash = crypto.scryptSync(raw, salt, KEY_LENGTH).toString("hex");
  return `${salt}:${hash}`;
}

function verifyPassword(raw, stored) {
  const [salt, hash] = String(stored).split(":");
  if (!salt || !hash) return false;
  const candidate = crypto.scryptSync(raw, salt, KEY_LENGTH);
  const expected = Buffer.from(hash, "hex");
  return candidate.length === expected.length && crypto.timingSafeEqual(candidate, expected);
}

class UserModel {
  constructor(db) {
    this.db = db;
  }

  findByEmail(email) {
    return get(this.db, "SELECT id, name, email, pass FROM users WHERE email = ?", [email]);
  }

  async create({ name, email, password }) {
    const { lastID } = await run(this.db, "INSERT INTO users (name, email, pass) VALUES (?, ?, ?)", [
      name,
      email,
      hashPassword(password),
    ]);
    return lastID;
  }

  checkPassword(user, raw) {
    return verifyPassword(raw, user.pass);
  }

  deleteWithDependents(userId) {
    return inTransaction(this.db, async () => {
      const user = await get(this.db, "SELECT id FROM users WHERE id = ?", [userId]);
      if (!user) throw new NotFoundError("Usuário não encontrado");
      await run(
        this.db,
        "DELETE FROM payments WHERE enrollment_id IN (SELECT id FROM enrollments WHERE user_id = ?)",
        [userId],
      );
      await run(this.db, "DELETE FROM enrollments WHERE user_id = ?", [userId]);
      await run(this.db, "DELETE FROM users WHERE id = ?", [userId]);
    });
  }
}

module.exports = { UserModel, hashPassword };
