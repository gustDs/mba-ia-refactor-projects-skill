module.exports = Object.freeze({
  port: Number(process.env.PORT) || 3000,
  databasePath: process.env.DATABASE_PATH || ":memory:",
  adminToken: process.env.ADMIN_TOKEN || null, // null = rotas admin bloqueadas (403)
});
