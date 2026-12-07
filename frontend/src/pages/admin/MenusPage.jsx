import { useEffect, useState } from "react";
import { Plus, Trash2, CheckCircle2 } from "lucide-react";
import { adminApi } from "../../api/adminApi";
import { useToast } from "../../context/ToastContext";
import { useConfirm } from "../../context/ConfirmContext";
import { LoadingSpinner, Modal, StatusBadge } from "../../components/common/UIPrimitives";
import { extractApiError, formatDate, getTomorrowISO } from "../../utils/formatters";

export default function MenusPage() {
  const [menus, setMenus] = useState([]);
  const [mealTypes, setMealTypes] = useState([]);
  const [loading, setLoading] = useState(true);
  const [open, setOpen] = useState(false);
  const [form, setForm] = useState({
    meal_date: getTomorrowISO(),
    meal_type: "",
    title: "",
    notes: "",
    is_published: false,
    items: [{ item_name: "", description: "" }],
  });
  const toast = useToast();
  const confirm = useConfirm();

  const load = async () => {
    setLoading(true);
    try {
      const [mRes, tRes] = await Promise.all([
        adminApi.getMenus(),
        adminApi.getMealTypes(),
      ]);
      setMenus(mRes.results || mRes);
      setMealTypes(tRes);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  const addItemRow = () =>
    setForm((f) => ({ ...f, items: [...f.items, { item_name: "", description: "" }] }));

  const updateItem = (idx, key, val) =>
    setForm((f) => ({
      ...f,
      items: f.items.map((it, i) => (i === idx ? { ...it, [key]: val } : it)),
    }));

  const removeItem = (idx) =>
    setForm((f) => ({ ...f, items: f.items.filter((_, i) => i !== idx) }));

  const handleCreate = async (e) => {
    e.preventDefault();
    try {
      await adminApi.createMenu({
        ...form,
        meal_type: Number(form.meal_type),
        items: form.items.filter((i) => i.item_name.trim()),
      });
      toast.success("Menu created!");
      setOpen(false);
      load();
    } catch (err) {
      toast.error(extractApiError(err, "Could not create menu."));
    }
  };

  const handlePublish = async (id) => {
    const ok = await confirm({
      title: "Publish this menu?",
      message: "Students will see it immediately. Published menus can no longer be deleted.",
      confirmLabel: "Publish",
    });
    if (!ok) return;
    try {
      await adminApi.publishMenu(id);
      toast.success("Menu published to students!");
      load();
    } catch (err) {
      toast.error(extractApiError(err));
    }
  };

  const handleDelete = async (id) => {
    const ok = await confirm({
      title: "Delete this draft menu?",
      message: "The menu and all its items will be removed.",
      confirmLabel: "Delete",
      danger: true,
    });
    if (!ok) return;
    try {
      await adminApi.deleteMenu(id);
      toast.info("Unpublished menu deleted.");
      load();
    } catch (err) {
      toast.error(extractApiError(err));
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Menu Management</h1>
          <p className="text-sm text-slate-500">
            Create and publish separate Lunch and Dinner menus for upcoming dates.
          </p>
        </div>
        <button
          onClick={() => {
            setForm({
              meal_date: getTomorrowISO(),
              meal_type: mealTypes[0] ? String(mealTypes[0].id) : "",
              title: "",
              notes: "",
              is_published: false,
              items: [{ item_name: "", description: "" }],
            });
            setOpen(true);
          }}
          className="btn-primary"
        >
          <Plus className="h-4 w-4" />
          Create Menu
        </button>
      </div>

      {loading ? (
        <LoadingSpinner />
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {menus.map((m) => (
            <div key={m.id} className="card p-5 space-y-3">
              <div className="flex items-start justify-between">
                <div>
                  <span className="text-xs font-bold uppercase text-brand-700">
                    {m.meal_type_name} &middot; {formatDate(m.meal_date)}
                  </span>
                  <h3 className="text-base font-bold text-slate-900">
                    {m.title || `${m.meal_type_name} Menu`}
                  </h3>
                </div>
                <StatusBadge
                  status={m.is_published ? "APPROVED" : "PENDING"}
                  label={m.is_published ? "Published" : "Draft"}
                />
              </div>

              <ul className="space-y-1 text-sm text-slate-700">
                {m.items.map((it) => (
                  <li key={it.id} className="flex gap-2">
                    <span className="text-amber-500">&bull;</span>
                    <span>
                      <strong>{it.item_name}</strong>
                      {it.description ? ` — ${it.description}` : ""}
                    </span>
                  </li>
                ))}
              </ul>

              <div className="pt-3 border-t border-slate-100 flex items-center justify-end gap-2">
                {!m.is_published && (
                  <>
                    <button
                      onClick={() => handlePublish(m.id)}
                      className="btn-primary py-1.5 px-3 text-xs"
                    >
                      <CheckCircle2 className="h-3.5 w-3.5" />
                      Publish
                    </button>
                    <button
                      onClick={() => handleDelete(m.id)}
                      className="btn-secondary py-1.5 px-3 text-xs text-rose-600"
                    >
                      <Trash2 className="h-3.5 w-3.5" />
                      Delete
                    </button>
                  </>
                )}
              </div>
            </div>
          ))}
        </div>
      )}

      <Modal open={open} onClose={() => setOpen(false)} title="Create Daily Menu">
        <form onSubmit={handleCreate} className="space-y-4">
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">
                Meal Date *
              </label>
              <input
                type="date"
                required
                value={form.meal_date}
                onChange={(e) => setForm({ ...form, meal_date: e.target.value })}
                className="input-field"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">
                Meal Type *
              </label>
              <select
                required
                value={form.meal_type}
                onChange={(e) => setForm({ ...form, meal_type: e.target.value })}
                className="input-field"
              >
                {mealTypes.map((mt) => (
                  <option key={mt.id} value={mt.id}>
                    {mt.name}
                  </option>
                ))}
              </select>
            </div>
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">
              Menu Title
            </label>
            <input
              value={form.title}
              onChange={(e) => setForm({ ...form, title: e.target.value })}
              placeholder="e.g. Friday Special Polao & Roast"
              className="input-field"
            />
          </div>

          <div className="space-y-2">
            <div className="flex items-center justify-between">
              <label className="text-xs font-semibold text-slate-700">Food Items *</label>
              <button
                type="button"
                onClick={addItemRow}
                className="text-xs font-semibold text-brand-700 hover:underline"
              >
                + Add Item
              </button>
            </div>
            {form.items.map((it, idx) => (
              <div key={idx} className="flex gap-2">
                <input
                  required
                  placeholder="Item name (e.g. Steamed Rice)"
                  value={it.item_name}
                  onChange={(e) => updateItem(idx, "item_name", e.target.value)}
                  className="input-field flex-1"
                />
                <input
                  placeholder="Description"
                  value={it.description}
                  onChange={(e) => updateItem(idx, "description", e.target.value)}
                  className="input-field flex-1"
                />
                {form.items.length > 1 && (
                  <button
                    type="button"
                    onClick={() => removeItem(idx)}
                    className="p-2 text-rose-500 hover:bg-rose-50 rounded-lg"
                  >
                    <Trash2 className="h-4 w-4" />
                  </button>
                )}
              </div>
            ))}
          </div>

          <label className="flex items-center gap-2 text-sm text-slate-700">
            <input
              type="checkbox"
              checked={form.is_published}
              onChange={(e) => setForm({ ...form, is_published: e.target.checked })}
              className="rounded border-slate-300"
            />
            Publish immediately to Student Portal
          </label>

          <div className="flex justify-end gap-2">
            <button type="button" onClick={() => setOpen(false)} className="btn-secondary">
              Cancel
            </button>
            <button type="submit" className="btn-primary">
              Save Menu
            </button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
