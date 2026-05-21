import express from "express";
import client from "prom-client";

const app = express();
const register = new client.Registry();
const port = 3000;

// Default metrics
client.collectDefaultMetrics({ register });

// Define http request total
const http_request_total = new client.Counter({
  name: "http_request_total",
  help: "Http request total",
  labelNames: ["method", "path", "status"],
  registers: [register],
});

// Define http request in progress
const http_request_in_progress = new client.Gauge({
  name: "http_request_in_progress",
  help: "Http request in progress",
  labelNames: ["method", "path"],
  registers: [register],
});

// Define how much time each request actually took
const http_request_duration_seconds = new client.Histogram({
  name: "http_request_duration_seconds",
  help: "Http request duration seconds",
  labelNames: ["method", "path", "status"],
  registers: [register]
});

let data = [];

// Middlewares
app.use(express.json());

app.use((req, res, next) => {
  const startTime = process.hrtime();

  http_request_in_progress.inc({
    method: req.method,
    path: req.path,
  });

  res.on("finish", () => {
    // ✅ correct duration calculation
    const [seconds, nanoseconds] = process.hrtime(startTime);
    const duration = seconds + nanoseconds / 1e9;

    http_request_total.inc({
      method: req.method,
      path: req.path,
      status: res.statusCode,
    });

    http_request_in_progress.dec({
      method: req.method,
      path: req.path,
    });

    http_request_duration_seconds.observe(
      {
        method: req.method,
        path: req.path,
        status: res.statusCode,
      },
      duration,
    );
  });

  next();
});

app.get("/", (req, res) => {
  res.send("Welcome to sample app!");
});

app.get("/items", (req, res) => {
  res
    .status(200)
    .send({ message: "Successfully processed GET request", items: data });
});

app.post("/items", (req, res) => {
  const body = req.body;
  const obj = {
    id: data.length,
    name: body.name,
    description: body.description,
  };
  data.push(obj);
  res
    .status(200)
    .send({ message: "Successfully added the new item", items: data });
});

app.patch("/items/:id", (req, res) => {
  const { id } = req.params;
  const body = req.body;
  const item = data.find((obj) => obj.id == id);

  if (!item) {
    return res.status(404).send({ message: "Item not found" });
  }

  item.name = body.name ?? item.name;
  item.description = body.description ?? item.description;

  res.send({ message: "Successfully updated the item", items: data });
});

app.delete("/items/:id", (req, res) => {
  const { id } = req.params;
  const initialLength = data.length;
  data = data.filter((obj) => obj.id != id);

  if (data.length === initialLength) {
    return res.status(404).send({ message: "Item not found" });
  }

  res
    .status(200)
    .send({ message: "Successfully deleted the item", items: data });
});

// Metrics endpoint
app.get("/metrics", async (req, res) => {
  res.setHeader("Content-Type", register.contentType);
  res.send(await register.metrics());
});

app.listen(port, () => {
  console.log(`Example app is running on http://localhost:${port}`);
});
