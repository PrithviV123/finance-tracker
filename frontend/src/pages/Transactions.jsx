import { useEffect, useRef, useState } from "react";
import { api } from "../api/client.js";

const money = (n) =>
  Number(n).toLocaleString(undefined, {
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  });

const today = () => new Date().toISOString().slice(0, 10);

const emptyForm = () => ({
  amount: "",
  type: "expense",
  category_id: "",
  occurred_on: today(),
  description: "",
});

export default function Transactions() {
  const [items, setItems] = useState([]);
  const [categories, setCategories] = useState([]);
  const [page, setPage] = useState(1);
  const [pages, setPages] = useState(1);
  const [typeFilter, setTypeFilter] = useState("");
  const [showModal, setShowModal] = useState(false);
  const [form, setForm] = useState(emptyForm());
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const fileRef = useRef(null);

  async function loadTransactions() {
    const params = { page, per_page: 20 };
    if (typeFilter) params.type = typeFilter;
    const { data } = await api.get("/api/transactions", { params });
    setItems(data.items);
    setPages(data.pages || 1);
  }

  async function loadCategories() {
    const { data } = await api.get("/api/categories");
    setCategories(data);
  }

  useEffect(() => {
    loadCategories();
  }, []);

  useEffect(() => {
    loadTransactions();
  }, [page, typeFilter]); // eslint-disable-line react-hooks/exhaustive-deps

  async function submit(e) {
    e.preventDefault();
    setError("");
    try {
      await api.post("/api/transactions", {
        amount: Number(form.amount),
        type: form.type,
        occurred_on: form.occurred_on,
        description: form.description || null,
        category_id: form.category_id ? Number(form.category_id) : null,
      });
      setShowModal(false);
      setForm(emptyForm());
      setPage(1);
      await Promise.all([loadTransactions(), loadCategories()]);
    } catch (err) {
      setError(err.response?.data?.error || "Could not save transaction.");
    }
  }

  async function remove(id) {
    if (!window.confirm("Delete this transaction?")) return;
    await api.delete(`/api/transactions/${id}`);
    await loadTransactions();
  }

  async function exportCsv() {
    const { data } = await api.get("/api/transactions/export", {
      responseType: "blob",
    });
    const url = URL.createObjectURL(data);
    const a = document.createElement("a");
    a.href = url;
    a.download = "transactions.csv";
    a.click();
    URL.revokeObjectURL(url);
  }

  async function importCsv(e) {
    const file = e.target.files?.[0];
    if (!file) return;
    setNotice("");
    setError("");
    const body = new FormData();
    body.append("file", file);
    try {
      const { data } = await api.post("/api/transactions/import", body);
      setNotice(
        `Imported ${data.created} transaction(s)` +
          (data.errors.length ? `, ${data.errors.length} row(s) skipped.` : ".")
      );
      setPage(1);
      await Promise.all([loadTransactions(), loadCategories()]);
    } catch (err) {
      setError(err.response?.data?.error || "Import failed.");
    } finally {
      if (fileRef.current) fileRef.current.value = "";
    }
  }

  return (
    <>
      <div className="page-head">
        <h2>Transactions</h2>
        <div className="toolbar">
          <select value={typeFilter} onChange={(e) => { setPage(1); setTypeFilter(e.target.value); }}>
            <option value="">All types</option>
            <option value="income">Income</option>
            <option value="expense">Expense</option>
          </select>
          <button className="btn ghost small" onClick={exportCsv}>
            Export CSV
          </button>
          <button
            className="btn ghost small"
            onClick={() => fileRef.current?.click()}
          >
            Import CSV
          </button>
          <input
            ref={fileRef}
            type="file"
            accept=".csv"
            hidden
            onChange={importCsv}
          />
          <button className="btn small" onClick={() => setShowModal(true)}>
            + Add
          </button>
        </div>
      </div>

      {notice && <div className="error-banner" style={{ background: "rgba(34,197,94,0.1)", borderColor: "rgba(34,197,94,0.4)", color: "#86efac" }}>{notice}</div>}
      {error && <div className="error-banner">{error}</div>}

      <div className="card">
        {items.length === 0 ? (
          <p className="empty">No transactions yet. Add one to get started.</p>
        ) : (
          <table>
            <thead>
              <tr>
                <th>Date</th>
                <th>Description</th>
                <th>Category</th>
                <th>Type</th>
                <th style={{ textAlign: "right" }}>Amount</th>
                <th></th>
              </tr>
            </thead>
            <tbody>
              {items.map((t) => (
                <tr key={t.id}>
                  <td className="muted">{t.occurred_on}</td>
                  <td>{t.description || "—"}</td>
                  <td>{t.category || <span className="muted">Uncategorized</span>}</td>
                  <td>
                    <span className={`pill ${t.type}`}>{t.type}</span>
                  </td>
                  <td
                    style={{ textAlign: "right" }}
                    className={t.type === "income" ? "amount-income" : "amount-expense"}
                  >
                    {t.type === "income" ? "+" : "−"}${money(t.amount)}
                  </td>
                  <td style={{ textAlign: "right" }}>
                    <button className="btn danger" onClick={() => remove(t.id)}>
                      Delete
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}

        {pages > 1 && (
          <div className="toolbar" style={{ marginTop: 16, justifyContent: "flex-end" }}>
            <button
              className="btn ghost small"
              disabled={page <= 1}
              onClick={() => setPage((p) => p - 1)}
            >
              Previous
            </button>
            <span className="muted small">
              Page {page} of {pages}
            </span>
            <button
              className="btn ghost small"
              disabled={page >= pages}
              onClick={() => setPage((p) => p + 1)}
            >
              Next
            </button>
          </div>
        )}
      </div>

      {showModal && (
        <div className="modal-backdrop" onClick={() => setShowModal(false)}>
          <form className="modal" onClick={(e) => e.stopPropagation()} onSubmit={submit}>
            <h3>Add transaction</h3>
            <div className="form-row">
              <div className="field">
                <label>Amount</label>
                <input
                  type="number"
                  step="0.01"
                  min="0.01"
                  value={form.amount}
                  onChange={(e) => setForm({ ...form, amount: e.target.value })}
                  required
                />
              </div>
              <div className="field">
                <label>Type</label>
                <select
                  value={form.type}
                  onChange={(e) => setForm({ ...form, type: e.target.value })}
                >
                  <option value="expense">Expense</option>
                  <option value="income">Income</option>
                </select>
              </div>
            </div>
            <div className="field">
              <label>Category</label>
              <select
                value={form.category_id}
                onChange={(e) => setForm({ ...form, category_id: e.target.value })}
              >
                <option value="">Uncategorized</option>
                {categories.map((c) => (
                  <option key={c.id} value={c.id}>
                    {c.name}
                  </option>
                ))}
              </select>
            </div>
            <div className="field">
              <label>Date</label>
              <input
                type="date"
                value={form.occurred_on}
                onChange={(e) => setForm({ ...form, occurred_on: e.target.value })}
                required
              />
            </div>
            <div className="field">
              <label>Description</label>
              <input
                type="text"
                value={form.description}
                maxLength={255}
                onChange={(e) => setForm({ ...form, description: e.target.value })}
              />
            </div>
            <div className="modal-actions">
              <button type="button" className="btn ghost" onClick={() => setShowModal(false)}>
                Cancel
              </button>
              <button className="btn">Save</button>
            </div>
          </form>
        </div>
      )}
    </>
  );
}
