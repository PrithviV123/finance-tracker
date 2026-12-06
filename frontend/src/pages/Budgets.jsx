import { useEffect, useState } from "react";
import { api } from "../api/client.js";

const MONTH_NAMES = [
  "January", "February", "March", "April", "May", "June",
  "July", "August", "September", "October", "November", "December",
];

export default function Budgets() {
  const now = new Date();
  const [year, setYear] = useState(now.getFullYear());
  const [month, setMonth] = useState(now.getMonth() + 1);

  const [categories, setCategories] = useState([]);
  const [budgets, setBudgets] = useState([]);
  const [drafts, setDrafts] = useState({});
  const [newCat, setNewCat] = useState({ name: "", kind: "expense", color: "#6366f1" });
  const [error, setError] = useState("");

  async function loadCategories() {
    const { data } = await api.get("/api/categories");
    setCategories(data);
  }

  async function loadBudgets() {
    const { data } = await api.get("/api/budgets", { params: { year, month } });
    setBudgets(data);
    const map = {};
    data.forEach((b) => (map[b.category_id] = { id: b.id, amount: b.amount }));
    setDrafts(map);
  }

  useEffect(() => {
    loadCategories();
  }, []);

  useEffect(() => {
    loadBudgets();
  }, [year, month]); // eslint-disable-line react-hooks/exhaustive-deps

  async function addCategory(e) {
    e.preventDefault();
    setError("");
    if (!newCat.name.trim()) return;
    try {
      await api.post("/api/categories", newCat);
      setNewCat({ name: "", kind: "expense", color: "#6366f1" });
      await loadCategories();
    } catch (err) {
      setError(err.response?.data?.error || "Could not add category.");
    }
  }

  async function deleteCategory(id) {
    if (!window.confirm("Delete this category? Its transactions become uncategorized."))
      return;
    await api.delete(`/api/categories/${id}`);
    await Promise.all([loadCategories(), loadBudgets()]);
  }

  async function saveBudget(categoryId) {
    setError("");
    const draft = drafts[categoryId];
    const amount = Number(draft?.amount);
    if (!amount || amount <= 0) {
      setError("Enter a positive budget amount.");
      return;
    }
    try {
      if (draft.id) {
        await api.put(`/api/budgets/${draft.id}`, { amount });
      } else {
        await api.post("/api/budgets", {
          category_id: categoryId,
          year,
          month,
          amount,
        });
      }
      await loadBudgets();
    } catch (err) {
      setError(err.response?.data?.error || "Could not save budget.");
    }
  }

  async function clearBudget(categoryId) {
    const draft = drafts[categoryId];
    if (!draft?.id) return;
    await api.delete(`/api/budgets/${draft.id}`);
    await loadBudgets();
  }

  const expenseCats = categories.filter((c) => c.kind === "expense");

  return (
    <>
      <div className="page-head">
        <h2>Budgets &amp; Categories</h2>
        <div className="toolbar">
          <select value={month} onChange={(e) => setMonth(Number(e.target.value))}>
            {MONTH_NAMES.map((name, i) => (
              <option key={name} value={i + 1}>
                {name}
              </option>
            ))}
          </select>
          <select value={year} onChange={(e) => setYear(Number(e.target.value))}>
            {[now.getFullYear(), now.getFullYear() - 1].map((y) => (
              <option key={y} value={y}>
                {y}
              </option>
            ))}
          </select>
        </div>
      </div>

      {error && <div className="error-banner">{error}</div>}

      <div className="grid charts-row">
        <div className="card">
          <h3>Monthly budgets · {MONTH_NAMES[month - 1]}</h3>
          {expenseCats.length === 0 ? (
            <p className="empty">Add an expense category first.</p>
          ) : (
            expenseCats.map((c) => {
              const draft = drafts[c.id] || { amount: "" };
              return (
                <div key={c.id} className="toolbar" style={{ marginBottom: 12 }}>
                  <span style={{ minWidth: 120 }}>
                    <span className="cat-dot" style={{ background: c.color }} />
                    {c.name}
                  </span>
                  <input
                    type="number"
                    step="0.01"
                    min="0"
                    placeholder="0.00"
                    style={{ maxWidth: 130 }}
                    value={draft.amount ?? ""}
                    onChange={(e) =>
                      setDrafts({
                        ...drafts,
                        [c.id]: { ...draft, amount: e.target.value },
                      })
                    }
                  />
                  <button className="btn small" onClick={() => saveBudget(c.id)}>
                    Save
                  </button>
                  {draft.id && (
                    <button className="btn danger" onClick={() => clearBudget(c.id)}>
                      Clear
                    </button>
                  )}
                </div>
              );
            })
          )}
        </div>

        <div className="card">
          <h3>Categories</h3>
          <form className="toolbar" onSubmit={addCategory} style={{ marginBottom: 16 }}>
            <input
              type="text"
              placeholder="New category"
              value={newCat.name}
              onChange={(e) => setNewCat({ ...newCat, name: e.target.value })}
            />
            <select
              value={newCat.kind}
              onChange={(e) => setNewCat({ ...newCat, kind: e.target.value })}
              style={{ maxWidth: 120 }}
            >
              <option value="expense">Expense</option>
              <option value="income">Income</option>
            </select>
            <input
              type="color"
              value={newCat.color}
              onChange={(e) => setNewCat({ ...newCat, color: e.target.value })}
              style={{ maxWidth: 50, padding: 4 }}
            />
            <button className="btn small">Add</button>
          </form>

          {categories.length === 0 ? (
            <p className="empty">No categories yet.</p>
          ) : (
            <table>
              <tbody>
                {categories.map((c) => (
                  <tr key={c.id}>
                    <td>
                      <span className="cat-dot" style={{ background: c.color }} />
                      {c.name}
                    </td>
                    <td>
                      <span className={`pill ${c.kind}`}>{c.kind}</span>
                    </td>
                    <td style={{ textAlign: "right" }}>
                      <button className="btn danger" onClick={() => deleteCategory(c.id)}>
                        Delete
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>
      </div>
    </>
  );
}
