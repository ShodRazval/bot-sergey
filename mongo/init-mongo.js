// Создание пользователя приложения в БД admin (дефолтный authSource pymongo),
// с ролью readWrite только на целевую БД.
//
// Код подключается через MongoClient(..., authMechanism='SCRAM-SHA-256')
// без явного authSource, поэтому пользователь обязан находиться в admin.

const dbName = process.env.MONGO_DATABASE_NAME;
const userName = process.env.MONGO_DB_USERNAME;
const userPassword = process.env.MONGO_DB_PASSWORD;

db = db.getSiblingDB("admin");
db.createUser({
  user: userName,
  pwd: userPassword,
  roles: [{ role: "readWrite", db: dbName }]
});