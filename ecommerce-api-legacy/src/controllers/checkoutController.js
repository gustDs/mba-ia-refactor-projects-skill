function makeCheckoutController({ checkoutService }) {
  return {
    async checkout(req, res) {
      const enrollmentId = await checkoutService.checkout(req.body);
      res.status(200).json({ msg: "Sucesso", enrollment_id: enrollmentId });
    },
  };
}

module.exports = { makeCheckoutController };
