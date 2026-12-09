const get = (db, sql, params = []) =>
  new Promise((resolve, reject) => db.get(sql, params, (err, row) => (err ? reject(err) : resolve(row))));

const all = (db, sql, params = []) =>
  new Promise((resolve, reject) => db.all(sql, params, (err, rows) => (err ? reject(err) : resolve(rows))));

const run = (db, sql, params = []) =>
  new Promise((resolve, reject) =>
    db.run(sql, params, function onRun(err) {
      if (err) return reject(err);
      resolve({ lastID: this.lastID, changes: this.changes });
    }));

// Uma conexão compartilhada: transações são enfileiradas para não intercalar BEGIN/COMMIT.
// ponytail: leituras fora de transação ainda podem ver escritas não commitadas; usar conexões separadas se virar problema.
const queues = new WeakMap();

function inTransaction(db, work) {
  const previous = queues.get(db) || Promise.resolve();
  const result = previous.then(async () => {
    await run(db, "BEGIN");
    try {
      const value = await work();
      await run(db, "COMMIT");
      return value;
    } catch (err) {
      await run(db, "ROLLBACK");
      throw err;
    }
  });
  queues.set(db, result.catch(() => {}));
  return result;
}

module.exports = { get, all, run, inTransaction };
