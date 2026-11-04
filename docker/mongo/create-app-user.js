const database = process.env.MONGO_DATABASE;

db.getSiblingDB("admin").createUser({
  user: process.env.MONGO_USER,
  pwd: process.env.MONGO_PASSWORD,
  roles: [
    { role: "readWrite", db: database },
    { role: "dbAdmin", db: database },
    { role: "clusterMonitor", db: "admin" },
  ],
});

db.getSiblingDB("admin").createUser({
  user: "exporter",
  pwd: process.env.EXPORTER_PASSWORD,
  roles: [{ role: "clusterMonitor", db: "admin" }],
});
