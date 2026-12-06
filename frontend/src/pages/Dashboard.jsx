import { useEffect, useMemo, useState } from "react";
import { api } from "../api/client.js";
import CategoryPieChart from "../charts/CategoryPieChart.jsx";
import MonthlyTrendChart from "../charts/MonthlyTrendChart.jsx";

const MONTH_NAMES = [
  "January", "February", "March", "April", "May", "June",
  "July", "August", "September", "October", "November", "December",
];

const money = (n) =>
  `$${Number(n).toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;

export default function Dashboard() {
  const now = new Date();
  const [year, setYear] = useState(now.getFullYear());
  const [month, setMonth] = useState(now.getMonth() + 1);

  const [summary, setSummary] = useState({ income: 0, expense: 0, net: 0 });
  const [byCategory, setByCategory] = useState([]);
  const [trend, setTrend] = useState([]);
  const [budgets, setBudgets] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let active = true;
    setLoading(true);
    const params = { year, month };
    Promise.all([
      api.get("/api/reports/summary", { params }),
      api.get("/api/reports/by-category", { params: { ...params, type: "expense" } }),
      api.get("/api/reports/monthly-trend", { params: { year } }),
      api.get("/api/reports/budget-status", { params }),
    ])
      .then(([s, c, t, b]) => {
        if (!active) return;
        setSummary(s.data);
        setByCategory(c.data);
        setTrend(t.data.months);
        setBudgets(b.data.budgets);
      })
      .finally(() => active && setLoading(false));
    return () => {
      active = false;
    };
  }, [year, month]);

  const years = useMemo(() => {
    const y = now.getFullYear();
    return [y, y - 1, y - 2];
  }, []); // eslint-disable-line react-hooks/exhaustive-deps

  return (
    <>
      <div className="page-head">
        <h2>Dashboard</h2>
        <div className="toolbar">
          <select value={month} onChange={(e) => setMonth(Number(e.target.value))}>
            {MONTH_NAMES.map((name, i) => (
              <option key={name} value={i + 1}>
                {name}
              </option>
            ))}
          </select>
          <select value={year} onChange={(e) => setYear(Number(e.target.value))}>
            {years.map((y) => (
              <option key={y} value={y}>
                {y}
              </option>
            ))}
          </select>
        </div>
      </div>

      {loading ? (
        <p className="muted">Loading…</p>
      ) : (
        <>
          <div className="grid stat-row">
            <div className="stat">
              <div className="label">Income</div>
              <div className="value income">{money(summary.income)}</div>
            </div>
            <div className="stat">
              <div className="label">Expenses</div>
              <div className="value expense">{money(summary.expense)}</div>
            </div>
            <div className="stat">
              <div className="label">Net</div>
              <div
                className={`value ${summary.net >= 0 ? "net-positive" : "net-negative"}`}
              >
                {money(summary.net)}
              </div>
            </div>
          </div>

          <div className="grid charts-row" style={{ marginTop: 18 }}>
            <div className="card">
              <h3>Spending by category · {MONTH_NAMES[month - 1]}</h3>
              <CategoryPieChart data={byCategory} />
            </div>
            <div className="card">
              <h3>Income vs. expense · {year}</h3>
              <MonthlyTrendChart months={trend} />
            </div>
          </div>

          <div className="card" style={{ marginTop: 18 }}>
            <h3>Budget status · {MONTH_NAMES[month - 1]} {year}</h3>
            {budgets.length === 0 ? (
              <p className="empty">
                No budgets set for this month. Add some on the Budgets page.
              </p>
            ) : (
              budgets.map((b) => {
                const pct = Math.min(b.pct_used, 100);
                return (
                  <div className="budget-item" key={b.category_id}>
                    <div className="row">
                      <span>{b.category}</span>
                      <span className={b.over_budget ? "amount-expense" : "muted"}>
                        {money(b.spent)} / {money(b.limit)}
                      </span>
                    </div>
                    <div className="bar">
                      <span
                        className={b.over_budget ? "over" : ""}
                        style={{ width: `${pct}%` }}
                      />
                    </div>
                  </div>
                );
              })
            )}
          </div>
        </>
      )}
    </>
  );
}
