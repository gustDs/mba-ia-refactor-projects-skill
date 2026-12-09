const logger = require("../logger");
const { AppError } = require("../models/errors");

const asyncHandler = (fn) => (req, res, next) => Promise.resolve(fn(req, res, next)).catch(next);

// Mantém o formato de resposta do projeto: texto simples nos erros.
function errorHandler(err, req, res, _next) {
  if (err instanceof AppError) return res.status(err.status).send(err.message);
  if (err.status >= 400 && err.status < 500) return res.status(err.status).send("Bad Request"); // ex.: JSON malformado
  logger.error(err);
  res.status(500).send("Erro interno");
}

module.exports = { asyncHandler, errorHandler };
