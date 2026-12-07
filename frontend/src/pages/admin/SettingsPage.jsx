import { useEffect, useState } from "react";
import { Save, Megaphone } from "lucide-react";
import { adminApi } from "../../api/adminApi";
import { useToast } from "../../context/ToastContext";
import { LoadingSpinner } from "../../components/common/UIPrimitives";
import { extractApiError } from "../../utils/formatters";

export default function SettingsPage() {
  const [settings, setSettings] = useState(null);
  const [announcement, setAnnouncement] = useState({
    title: "",
    body: "",
    priority: "NORMAL",
  });
  const [loading, setLoading] = useState(true);
  const toast = useToast();

  useEffect(() => {
    adminApi
      .getSettings()
      .then(setSettings)
      .finally(() => setLoading(false));
  }, []);

  const handleSaveSettings = async (e) => {
    e.preventDefault();
    try {
      const updated = await adminApi.updateSettings(settings);
      setSettings(updated);
      toast.success("Dining rules and deadlines updated!");
    } catch (err) {
      toast.error(extractApiError(err));
    }
  };

  const handlePostAnnouncement = async (e) => {
    e.preventDefault();
    try {
      await adminApi.createAnnouncement(announcement);
      toast.success("Announcement published to Student Portal!");
      setAnnouncement({ title: "", body: "", priority: "NORMAL" });
    } catch (err) {
      toast.error(extractApiError(err));
    }
  };

  if (loading || !settings) return <LoadingSpinner />;

  return (
    <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
      <form onSubmit={handleSaveSettings} className="card p-6 space-y-4">
        <h2 className="text-lg font-bold text-slate-900">Dining Rules &amp; Deadlines</h2>
        <div className="grid grid-cols-2 gap-4">
          {[
            ["lunch_request_deadline_hours", "Lunch Cutoff (hrs before)"],
            ["dinner_request_deadline_hours", "Dinner Cutoff (hrs before)"],
            ["cancellation_deadline_hours", "Cancellation Cutoff (hrs before)"],
            ["max_advance_request_days", "Max Advance Days"],
            ["qr_grace_minutes_before", "QR Grace Before (mins)"],
            ["qr_grace_minutes_after", "QR Grace After (mins)"],
          ].map(([key, label]) => (
            <div key={key}>
              <label className="block text-xs font-semibold text-slate-700 mb-1">
                {label}
              </label>
              <input
                type="number"
                min="0"
                value={settings[key]}
                onChange={(e) =>
                  setSettings({ ...settings, [key]: Number(e.target.value) })
                }
                className="input-field"
              />
            </div>
          ))}
        </div>
        <label className="flex items-center gap-2 text-sm text-slate-700">
          <input
            type="checkbox"
            checked={settings.auto_approve_requests}
            onChange={(e) =>
              setSettings({ ...settings, auto_approve_requests: e.target.checked })
            }
          />
          Auto-approve new student meal requests &amp; issue QR tokens immediately
        </label>
        <button type="submit" className="btn-primary">
          <Save className="h-4 w-4" />
          Save Dining Rules
        </button>
      </form>

      <form onSubmit={handlePostAnnouncement} className="card p-6 space-y-4">
        <div className="flex items-center gap-2">
          <Megaphone className="h-5 w-5 text-amber-500" />
          <h2 className="text-lg font-bold text-slate-900">Post Student Announcement</h2>
        </div>
        <div>
          <label className="block text-xs font-semibold text-slate-700 mb-1">
            Title *
          </label>
          <input
            required
            value={announcement.title}
            onChange={(e) => setAnnouncement({ ...announcement, title: e.target.value })}
            placeholder="e.g. Special Friday Feast Schedule"
            className="input-field"
          />
        </div>
        <div>
          <label className="block text-xs font-semibold text-slate-700 mb-1">
            Priority
          </label>
          <select
            value={announcement.priority}
            onChange={(e) =>
              setAnnouncement({ ...announcement, priority: e.target.value })
            }
            className="input-field"
          >
            <option value="NORMAL">Normal</option>
            <option value="IMPORTANT">Important</option>
            <option value="URGENT">Urgent</option>
          </select>
        </div>
        <div>
          <label className="block text-xs font-semibold text-slate-700 mb-1">
            Message *
          </label>
          <textarea
            required
            rows={4}
            value={announcement.body}
            onChange={(e) => setAnnouncement({ ...announcement, body: e.target.value })}
            className="input-field"
          />
        </div>
        <button type="submit" className="btn-primary">
          Publish Announcement
        </button>
      </form>
    </div>
  );
}
