assert.equal(base.N, 8389);
assert.equal(routes.length, 177);
assert.equal(base.above, 1524);
assert.equal(fixed(base.mean), "3.96");
assert.ok($("main").innerHTML.includes("Colorado"));
assert.equal(($("main").innerHTML.match(/<path /g) || []).length, 49);
order = "slow";
render();
assert.ok($("main").innerHTML.includes("Minnesota"));
detail(routes[0]);
assert.ok($("trail").innerHTML.includes("R05243"));
f.limit = 4;
render();
assert.equal(base.above, 3336);
f.State = "California";
render();
assert.equal(base.N, 1686);
f.Product = "Fizzy Lifting Drinks";
render();
reset();
mode = "recorded";
render();
assert.equal(fixed(base.mean), "1321.85");
mode = "screened";
render();
assert.equal(base.n, 0);
assert.equal(base.rate, null);
reset();
f.Country = "Canada";
render();
assert.equal(base.N, 160);
for (const s of ["overview", "audit", "modes", "routes"]) {
  tab = s;
  render();
  assert.ok(!$("main").innerHTML.includes("undefined"));
  assert.ok(!$("main").innerHTML.includes("NaN"));
}
f.State = "Texas";
render();
assert.equal(list.length, 0);
reset();
filterForm();
console.log(
  "Data, 49 geographies, thresholds, all tabs, detail, empty states and alternate timing checks passed.",
);
