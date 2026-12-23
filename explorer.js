const el = id => document.getElementById(id);
const format = n => n.toLocaleString("en-US");
const percent = x => (100 * x).toFixed(2) + "%";
const dollars = n => n >= 1e9 ? "$" + (n/1e9).toFixed(2) + "bn" : "$" + (n/1e6).toFixed(2) + "m";
function cards(id, pairs) {
  el(id).replaceChildren(...pairs.map(([title, value]) => {
    const box = document.createElement("div");
    const number = document.createElement("b");
    number.textContent = value;
    box.append(title, number);
    return box;
  }));
}
// These two CSV exports contain numeric fields only.
async function numericRows(path) {
  const response = await fetch(path);
  if (!response.ok) throw new Error(path);
  const [head, ...rows] = (await response.text()).trim().split(/\r?\n/);
  const keys = head.split(",");
  return rows.map(line => {
    const values = line.split(",").map(Number);
    if (values.length !== keys.length || !values.every(Number.isFinite)) throw new Error(path);
    return Object.fromEntries(keys.map((k,i) => [k, values[i]]));
  });
}
function portfolio(rows) {
  const select = el("year");
  for (const row of rows) {
    const year = String(row.fiscal_year);
    select.add(new Option(year,year));
    const button = document.createElement("button");
    const label = percent(row.defaults/row.loans);
    button.title = "FY" + year + " — " + label;
    button.setAttribute("aria-label",button.title);
    button.dataset.year = year;
    button.innerHTML = "<span>" + label + "</span><i style='height:" + row.default_pct*14 + "px'></i>" + year;
    button.onclick = () => { select.value = select.value === year ? "all" : year; update(); };
    el("plot").append(button);
  }
  function update() {
    const active = rows.filter(r => select.value === "all" || String(r.fiscal_year) === select.value);
    const total = key => active.reduce((s,r) => s+r[key],0);
    cards("portfolio", [["Resolved loans",format(total("loans"))],["Charge-offs",format(total("defaults"))],
      ["Charge-off rate",percent(total("defaults")/total("loans"))],["Gross charge-offs",dollars(total("gross_loss_usd"))]]);
    for (const b of el("plot").children) b.setAttribute("aria-pressed", b.dataset.year === select.value);
    el("context").textContent = active.length > 1 ?
      "FY2018 had the highest rate (10.27%). FY2017 had the most gross charge-offs ($691.92m). Select a bar to see its totals." :
      "FY" + select.value + " approvals averaged $" + format(Math.round(total("gross_loss_usd")/total("defaults"))) +
      " per charge-off. Later cohorts had less time to resolve. Select the bar again to reset.";
  }
  select.onchange = update;
  update();
}
function simulation(rows) {
  const select = el("threshold");
  rows.forEach((r,i) => {
    const chosen = Math.abs(r.cutoff - 0.173941) < 0.000001;
    select.add(new Option(chosen ? "0.173941 (selected)" : String(+r.cutoff.toFixed(6)),String(i),chosen,chosen));
  });
  select.onchange = () => {
    const row = rows[select.value];
    cards("results",[["Charge-offs captured",format(row.tp)],["Repaid loans declined",format(row.fp)],
      ["Recall",percent(row.recall)],["Gross exposure",dollars(row.gross_loss_avoided_usd)]]);
    el("tradeoff").textContent = (row.flagged ? percent(row.precision) + " of the " + format(row.flagged) +
      " declined loans charged off." : "No loans were declined, so precision is undefined.") +
      " The rule missed " + format(row.fn) + " charge-offs. Gross exposure is the historical amount in the declined group. Net savings are unknown.";
  };
  select.onchange();
}
const pages = [
  ["01-portfolio-overview","FY2017 approvals generated more gross charge-offs than FY2018 approvals despite a lower rate. Compare both charts before prioritizing a cohort."],
  ["02-risk-drivers","Loans above $1m had a 4.89% charge-off rate. The average amount per event was about 48 times that of loans up to $50k."],
  ["03-approval-decision","The review queue contains 5,996 loans. Only 158 of 7,604 test charge-offs sit in the reject band. A supervised review pilot would help measure the trade-off."]
];
const tabs = [...el("tabs").children];
tabs.forEach((button, i) => {
  button.onclick = () => {
    tabs.forEach(t => t.setAttribute("aria-pressed",t === button));
    el("shot").src = el("large").href = "images/" + pages[i][0] + ".png?v=2";
    el("shot").alt = button.textContent + " dashboard";
    el("caption").textContent = pages[i][1];
  };
});
tabs[0].onclick();
Promise.all([numericRows("reports/sql/query_02.csv").then(portfolio),numericRows("reports/model/cutoffs.csv").then(simulation)])
  .catch(() => { el("error").textContent = "Could not load the summaries. Open the hosted site or see the report screenshots below."; });

