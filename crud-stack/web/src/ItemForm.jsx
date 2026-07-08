import React, { useEffect, useState } from "react";

const EMPTY = { name: "", description: "", price: "0", quantity: "0" };

export default function ItemForm({ initial, onSubmit, onCancel, busy }) {
  const [form, setForm] = useState(EMPTY);

  useEffect(() => {
    if (initial) {
      setForm({
        name: initial.name ?? "",
        description: initial.description ?? "",
        price: String(initial.price ?? "0"),
        quantity: String(initial.quantity ?? "0"),
      });
    } else {
      setForm(EMPTY);
    }
  }, [initial]);

  const editing = Boolean(initial);

  function update(field, value) {
    setForm((f) => ({ ...f, [field]: value }));
  }

  function submit(e) {
    e.preventDefault();
    onSubmit({
      name: form.name.trim(),
      description: form.description.trim() || null,
      price: form.price === "" ? 0 : Number(form.price),
      quantity: form.quantity === "" ? 0 : Number(form.quantity),
    });
  }

  return (
    <form className="card form" onSubmit={submit}>
      <h2>{editing ? `Edit item #${initial.id}` : "Add new item"}</h2>

      <label>
        Name
        <input
          required
          value={form.name}
          onChange={(e) => update("name", e.target.value)}
          placeholder="Widget"
        />
      </label>

      <label>
        Description
        <textarea
          rows={2}
          value={form.description}
          onChange={(e) => update("description", e.target.value)}
          placeholder="Optional description"
        />
      </label>

      <div className="row">
        <label>
          Price
          <input
            type="number"
            min="0"
            step="0.01"
            value={form.price}
            onChange={(e) => update("price", e.target.value)}
          />
        </label>
        <label>
          Quantity
          <input
            type="number"
            min="0"
            step="1"
            value={form.quantity}
            onChange={(e) => update("quantity", e.target.value)}
          />
        </label>
      </div>

      <div className="actions">
        <button type="submit" className="primary" disabled={busy}>
          {editing ? "Save changes" : "Create item"}
        </button>
        {editing && (
          <button type="button" onClick={onCancel} disabled={busy}>
            Cancel
          </button>
        )}
      </div>
    </form>
  );
}
