const sqlite3 = require("sqlite3");
const { get, run } = require("./query");

const SCHEMA = [
  "CREATE TABLE IF NOT EXISTS users (id INTEGER PRIMARY KEY, name TEXT, email TEXT UNIQUE, pass TEXT)",
  "CREATE TABLE IF NOT EXISTS courses (id INTEGER PRIMARY KEY, title TEXT, price REAL, active INTEGER)",
  "CREATE TABLE IF NOT EXISTS enrollments (id INTEGER PRIMARY KEY, user_id INTEGER, course_id INTEGER)",
  "CREATE TABLE IF NOT EXISTS payments (id INTEGER PRIMARY KEY, enrollment_id INTEGER, amount REAL, status TEXT)",
  "CREATE TABLE IF NOT EXISTS audit_logs (id INTEGER PRIMARY KEY, action TEXT, created_at DATETIME)",
];

function open(path) {
  return new Promise((resolve, reject) => {
    const db = new sqlite3.Database(path, (err) => (err ? reject(err) : resolve(db)));
  });
}

// Dados de demonstração; a senha passa pelo mesmo hash usado no cadastro.
async function seed(db, hashPassword) {
  await run(db, "INSERT INTO users (name, email, pass) VALUES (?, ?, ?)", [
    "Leonan",
    "leonan@fullcycle.com.br",
    hashPassword("123"),
  ]);
  await run(db, "INSERT INTO courses (title, price, active) VALUES (?, ?, 1), (?, ?, 1)", [
    "Clean Architecture", 997.0, "Docker", 497.0,
  ]);
  await run(db, "INSERT INTO enrollments (user_id, course_id) VALUES (1, 1)");
  await run(db, "INSERT INTO payments (enrollment_id, amount, status) VALUES (1, 997.0, 'PAID')");
}

async function createDatabase(path, { hashPassword }) {
  const db = await open(path);
  for (const statement of SCHEMA) await run(db, statement);
  const { count } = await get(db, "SELECT COUNT(*) AS count FROM users");
  if (count === 0) await seed(db, hashPassword);
  return db;
}

module.exports = { createDatabase };
