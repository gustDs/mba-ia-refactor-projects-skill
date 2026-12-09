const crypto = require("node:crypto");
const { ForbiddenError } = require("../models/errors");

const safeEqual = (a, b) => {
  const bufA = Buffer.from(a);
  const bufB = Buffer.from(b);
  return bufA.length === bufB.length && crypto.timingSafeEqual(bufA, bufB);
};

function makeRequireAdmin(adminToken) {
  return (req, res, next) => {
    if (!adminToken || !safeEqual(req.get("X-Admin-Token") || "", adminToken)) {
      return next(new ForbiddenError("Acesso administrativo requerido"));
    }
    next();
  };
}

module.exports = { makeRequireAdmin };
