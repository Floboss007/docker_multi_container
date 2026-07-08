import React, { useEffect, useState, useCallback } from "react";
import { api, fetchReady } from "./api.js";
import ItemForm from "./ItemForm.jsx";

export default function App() {
  const [items, setItems] = useState([]);
  const [editing, setEditing] = useState(null);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState(null);
  const [health, setHealth] = useState(null);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await api.listItems();
      setItems(data);
    } catch (e) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  // Poll readiness so the header badge reflects backend health.
  useEffect(() => {
    let alive = true;
    const tick = async () => {
      try {
        const h = await fetchReady();
        if (alive) setHealth(h);
      } catch {
        if (alive) setHealth({ status: "down" });
      }
    };
    tick();
    const id = setInterval(tick, 5000);
    return () => {
      alive = false;
      clearInterval(id);
    };
  }, []);

  async function handleCreate(payload) {
    setBusy(true);
    setError(null);
    try {
      await api.createItem(payload);
      await load();
    } catch (e) {
      setError(e.message);
    } finally {
      setBusy(false);
    }
  }

  async function handleUpdate(payload) {
    setBusy(true);
    setError(null);
    try {
      await api.updateItem(editing.id, payload);
      setEditing(null);
      await load();
    } catch (e) {
      setError(e.message);
    } finally {
      setBusy(false);
    }
  }

  async function handleDelete(id) {
    if (!confirm(`Delete item #${id}?`)) return;
    setBusy(true);
    setError(null);
    try {
      await api.deleteItem(id);
      if (editing && editing.id === id) setEditing(null);
      await load();
    } catch (e) {
      setError(e.message);
    } finally {
      setBusy(false);
    }
  }

  const badge = (label, ok) => (
    <span className={`pill ${ok ? "ok" : "bad"}`}>
      {label} {ok ? "●" : "○"}
    </span>
  );

  return (
    <div className="wrap">
      <header>
        <div>
          <h1>Inventory</h1>
          <p className="sub">FastAPI · Postgres · Memcached · RabbitMQ · React</p>
        </div>
        <div className="health">
          {health ? (
            <>
              {badge("api", health.status === "ok" || health.status === "degraded")}
              {badge("db", health.postgres)}
              {badge("cache", health.memcached)}
              {badge("mq", health.rabbitmq)}
            </>
          ) : (
            <span className="pill">checking…</span>
          )}
        </div>
      </header>

      {error && <div className="banner error">⚠ {error}</div>}

      <div className="grid">
        <section>
          <div className="card">
            <div className="card-head">
              <h2>Items ({items.length})</h2>
              <button onClick={load} disabled={loading}>
                Refresh
              </button>
            </div>

            {loading ? (
              <p className="muted">Loading…</p>
            ) : items.length === 0 ? (
              <p className="muted">No items yet. Create one on the right →</p>
            ) : (
              <table>
                <thead>
                  <tr>
                    <th>#</th>
                    <th>Name</th>
                    <th>Description</th>
                    <th className="num">Price</th>
                    <th className="num">Qty</th>
                    <th></th>
                  </tr>
                </thead>
                <tbody>
                  {items.map((it) => (
                    <tr key={it.id} className={editing?.id === it.id ? "sel" : ""}>
                      <td>{it.id}</td>
                      <td className="strong">{it.name}</td>
                      <td className="muted">{it.description || "—"}</td>
                      <td className="num">${Number(it.price).toFixed(2)}</td>
                      <td className="num">{it.quantity}</td>
                      <td className="rowactions">
                        <button onClick={() => setEditing(it)}>Edit</button>
                        <button
                          className="danger"
                          onClick={() => handleDelete(it.id)}
                        >
                          Delete
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            )}
          </div>
        </section>

        <aside>
          <ItemForm
            initial={editing}
            busy={busy}
            onSubmit={editing ? handleUpdate : handleCreate}
            onCancel={() => setEditing(null)}
          />
        </aside>
      </div>

      <footer className="muted">
        Reads are cached in Memcached; every write publishes an event to RabbitMQ
        consumed by the worker.
      </footer>
    </div>
  );
}
