import express from "express";
const app = express();
const port = 3000;

// Middleware to parse JSON bodies
app.use(express.json());

// Generic data structure {id: number, name: string, description: string}
let data = [];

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
    return res.status(404).send({ message: "Error deleting the item" });
  }

  res
    .status(200)
    .send({ message: "Successfully deleted the item", items: data });
});

app.listen(port, () => {
  console.log(`Example app is running on http://localhost:${port}`);
});
