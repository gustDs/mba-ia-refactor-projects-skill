const { NotFoundError } = require("../models/errors");

function makeUserController({ userModel }) {
  return {
    async remove(req, res) {
      const userId = Number(req.params.id);
      if (!Number.isInteger(userId) || userId <= 0) throw new NotFoundError("Usuário não encontrado");
      await userModel.deleteWithDependents(userId);
      res.send("Usuário deletado");
    },
  };
}

module.exports = { makeUserController };
