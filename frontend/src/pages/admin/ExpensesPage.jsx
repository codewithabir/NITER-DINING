import { useEffect, useState } from "react";
import { Plus, Trash2, Paperclip } from "lucide-react";
import { adminApi } from "../../api/adminApi";
import { useToast } from "../../context/ToastContext";
import { LoadingSpinner, Modal } from "../../components/common/UIPrimitives";
import {
  extractApiError,
  formatBDT,
  formatDate,
  getTodayISO,
} from "../../utils/formatters";

export default function ExpensesPage() {
  const [expenses, setExpenses] = useState([]);
  const [categories, setCategories] = useState([]);
  const [loading, setLoading] = useState(true);
  const [open, setOpen] = useState(false);
  const [categoryId, setCategoryId] = useState("");
  const [expenseDate, setExpenseDate] = useState(getTodayISO());
  const [description, setDescription] = useState("");
  const [receiptFile, setReceiptFile] = useState(null);
  const [items, setItems] = useState([
    { item_name: "", quantity: "1", unit: "kg", unit_price: "" },
  ]);
  const toast = useToast();

  const load = async () => {
    setLoading(true);
    try {
      const [eRes, cRes] = await Promise.all([
        adminApi.getExpenses(),
        adminApi.getExpenseCategories(),
      ]);
      setExpenses(eRes.results || eRes);
      setCategories(cRes);
      if (cRes.length && !categoryId) setCategoryId(String(cRes[0].id));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  const previewTotal = items.reduce(
    (sum, it) => sum + Number(it.quantity || 0) * Number(it.unit_price || 0),
    0
  );

  const handleSubmit = async (e) => {
    e.preventDefault();
    const fd = new FormData();
    fd.append("category", categoryId);
    fd.append("expense_date", expenseDate);
    fd.append("description", description);
    fd.append("items", JSON.stringify(items));
    if (receiptFile) fd.append("receipt_image", receiptFile);

    try {
      await adminApi.createExpense(fd);
      toast.success("Dining expense recorded!");
      setOpen(false);
      setDescription("");
      setReceiptFile(null);
      setItems([{ item_name: "", quantity: "1", unit: "kg", unit_price: "" }]);
      load();
    } catch (err) {
      toast.error(extractApiError(err, "Could not save expense."));
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Bazar &amp; Expense Management</h1>
          <p className="text-sm text-slate-500">
            Itemized daily bazar and operational expenses with server-calculated subtotals.
          </p>
        </div>
        <button onClick={() => setOpen(true)} className="btn-primary">
          <Plus className="h-4 w-4" />
          Add Expense
        </button>
      </div>

      {loading ? (
        <LoadingSpinner />
      ) : (
        <div className="space-y-4">
          {expenses.map((exp) => (
            <div key={exp.id} className="card p-5">
              <div className="flex flex-wrap items-start justify-between gap-2 pb-3 border-b border-slate-100">
                <div>
                  <span className="text-xs font-bold uppercase text-brand-700">
                    {exp.category_name} &middot; {formatDate(exp.expense_date)}
                  </span>
                  <p className="text-sm text-slate-600 mt-0.5">
                    {exp.description || "No description"} &middot; Entered by{" "}
                    {exp.entered_by_name}
                  </p>
                </div>
                <div className="text-right">
                  <p className="text-lg font-bold text-slate-900">
                    {formatBDT(exp.total_amount)}
                  </p>
                  {exp.receipt_image && (
                    <a
                      href={exp.receipt_image}
                      target="_blank"
                      rel="noreferrer"
                      className="inline-flex items-center gap-1 text-xs text-brand-700 hover:underline"
                    >
                      <Paperclip className="h-3 w-3" />
                      View Receipt
                    </a>
                  )}
                </div>
              </div>
              <div className="mt-3 grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-2">
                {exp.items.map((it) => (
                  <div
                    key={it.id}
                    className="rounded-lg bg-slate-50 px-3 py-2 text-xs flex justify-between"
                  >
                    <span>
                      <strong>{it.item_name}</strong> ({it.quantity} {it.unit} &times;{" "}
                      {formatBDT(it.unit_price)})
                    </span>
                    <span className="font-semibold">{formatBDT(it.subtotal)}</span>
                  </div>
                ))}
              </div>
            </div>
          ))}
        </div>
      )}

      <Modal
        open={open}
        onClose={() => setOpen(false)}
        title="Record Bazar / Dining Expense"
        maxWidth="max-w-2xl"
      >
        <form onSubmit={handleSubmit} className="space-y-4">
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">
                Category *
              </label>
              <select
                required
                value={categoryId}
                onChange={(e) => setCategoryId(e.target.value)}
                className="input-field"
              >
                {categories.map((c) => (
                  <option key={c.id} value={c.id}>
                    {c.name} {c.is_bazar ? "(Bazar)" : "(Other)"}
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">
                Expense Date *
              </label>
              <input
                type="date"
                required
                value={expenseDate}
                onChange={(e) => setExpenseDate(e.target.value)}
                className="input-field"
              />
            </div>
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">
              Description
            </label>
            <input
              value={description}
              onChange={(e) => setDescription(e.target.value)}
              placeholder="e.g. Morning bazar from Savar market"
              className="input-field"
            />
          </div>

          <div className="space-y-2">
            <div className="flex items-center justify-between">
              <label className="text-xs font-semibold text-slate-700">
                Expense Items *
              </label>
              <button
                type="button"
                onClick={() =>
                  setItems([
                    ...items,
                    { item_name: "", quantity: "1", unit: "kg", unit_price: "" },
                  ])
                }
                className="text-xs font-semibold text-brand-700 hover:underline"
              >
                + Add Item
              </button>
            </div>
            {items.map((it, idx) => (
              <div key={idx} className="grid grid-cols-12 gap-2 items-center">
                <input
                  required
                  placeholder="Item"
                  value={it.item_name}
                  onChange={(e) =>
                    setItems(
                      items.map((row, i) =>
                        i === idx ? { ...row, item_name: e.target.value } : row
                      )
                    )
                  }
                  className="input-field col-span-4"
                />
                <input
                  required
                  type="number"
                  step="0.01"
                  min="0.01"
                  placeholder="Qty"
                  value={it.quantity}
                  onChange={(e) =>
                    setItems(
                      items.map((row, i) =>
                        i === idx ? { ...row, quantity: e.target.value } : row
                      )
                    )
                  }
                  className="input-field col-span-2"
                />
                <input
                  required
                  placeholder="Unit"
                  value={it.unit}
                  onChange={(e) =>
                    setItems(
                      items.map((row, i) =>
                        i === idx ? { ...row, unit: e.target.value } : row
                      )
                    )
                  }
                  className="input-field col-span-2"
                />
                <input
                  required
                  type="number"
                  step="0.01"
                  min="0"
                  placeholder="Unit ৳"
                  value={it.unit_price}
                  onChange={(e) =>
                    setItems(
                      items.map((row, i) =>
                        i === idx ? { ...row, unit_price: e.target.value } : row
                      )
                    )
                  }
                  className="input-field col-span-3"
                />
                <button
                  type="button"
                  disabled={items.length === 1}
                  onClick={() => setItems(items.filter((_, i) => i !== idx))}
                  className="col-span-1 text-rose-500 disabled:opacity-30"
                >
                  <Trash2 className="h-4 w-4" />
                </button>
              </div>
            ))}
            <p className="text-right text-sm font-bold text-slate-800 pt-1">
              Estimated Total: {formatBDT(previewTotal)}
            </p>
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">
              Receipt Image (Optional)
            </label>
            <input
              type="file"
              accept="image/*"
              onChange={(e) => setReceiptFile(e.target.files?.[0] || null)}
              className="text-xs text-slate-600"
            />
          </div>

          <div className="flex justify-end gap-2">
            <button type="button" onClick={() => setOpen(false)} className="btn-secondary">
              Cancel
            </button>
            <button type="submit" className="btn-primary">
              Save Expense
            </button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
