const path = require("node:path");
process.chdir(path.join(__dirname, "..", "docs"));
const fs = require("fs"),
  vm = require("vm"),
  assert = require("assert");
const elements = {},
  document = {
    getElementById: (id) =>
      (elements[id] ??= {
        value: "",
        innerHTML: "",
        textContent: "",
        dataset: {},
        showModal() {},
        close() {},
      }),
    querySelectorAll: (s) => [],
  };
vm.runInNewContext(
  fs.readFileSync("data.js", "utf8") +
    "\n" +
    fs.readFileSync("dashboard.js", "utf8") +
    "\n" +
    fs.readFileSync(path.join(__dirname, "checks.js"), "utf8"),
  { document, console, assert },
);
