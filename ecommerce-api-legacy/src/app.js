const express = require("express");
const config = require("./config");
const logger = require("./logger");
const { createDatabase } = require("./database/connection");
const { UserModel, hashPassword } = require("./models/userModel");
const { CourseModel } = require("./models/courseModel");
const { EnrollmentModel } = require("./models/enrollmentModel");
const { ReportModel } = require("./models/reportModel");
const { PaymentService } = require("./services/paymentService");
const { CheckoutService } = require("./services/checkoutService");
const { makeCheckoutController } = require("./controllers/checkoutController");
const { makeReportController } = require("./controllers/reportController");
const { makeUserController } = require("./controllers/userController");
const { makeRequireAdmin } = require("./middlewares/auth");
const { errorHandler } = require("./middlewares/errorHandler");
const { buildRouter } = require("./routes");

async function createApp(cfg = config) {
  const db = await createDatabase(cfg.databasePath, { hashPassword });

  const userModel = new UserModel(db);
  const courseModel = new CourseModel(db);
  const enrollmentModel = new EnrollmentModel(db);
  const reportModel = new ReportModel(db);
  const checkoutService = new CheckoutService({
    db, userModel, courseModel, enrollmentModel, paymentService: new PaymentService(),
  });

  const app = express();
  app.use(express.json());
  app.use(buildRouter({
    checkoutController: makeCheckoutController({ checkoutService }),
    reportController: makeReportController({ reportModel }),
    userController: makeUserController({ userModel }),
    requireAdmin: makeRequireAdmin(cfg.adminToken),
  }));
  app.use(errorHandler);
  return app;
}

if (require.main === module) {
  createApp()
    .then((app) => app.listen(config.port, () => logger.info(`LMS API rodando na porta ${config.port}`)))
    .catch((err) => {
      logger.error(err);
      process.exit(1);
    });
}

module.exports = { createApp };
