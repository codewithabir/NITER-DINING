import React, { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { GraduationCap, LogOut } from "lucide-react";
import { api } from "../../lib/api";
import { useAuth } from "../../lib/auth";
import { useToast } from "../../components/Toast";

export default function StudentOnboarding() {
  const { user, completeOnboarding, logout } = useAuth();
  const navigate = useNavigate();
  const toast = useToast();

  const [batches, setBatches] = useState([]);
  const [studentId, setStudentId] = useState("");
  const [batchId, setBatchId] = useState("");
  const [fullName, setFullName] = useState(user?.full_name || "");
  const [department, setDepartment] = useState("Textile Engineering");
  const [session, setSession] = useState("");
  const [phone, setPhone] = useState("");
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    api
      .get("/auth/batches/")
      .then(({ data }) => {
        setBatches(data);
        if (data.length > 0) setBatchId(String(data[0].id));
      })
      .catch(() => toast("Failed to load batches", "error"));
  }, []);

  const submit = async (e) => {
    e.preventDefault();
    setSaving(true);
    try {
      await completeOnboarding({
        student_id: studentId.trim(),
        batch: Number(batchId),
        full_name: fullName.trim(),
        department: department.trim() || "Textile Engineering",
        session: session.trim(),
        phone: phone.trim(),
      });
      toast("Student profile completed! Welcome to NITER Dining.", "success");
      navigate("/student", { replace: true });
    } catch (err) {
      const data = err.response?.data;
      const msg =
        data?.detail ||
        data?.student_id?.[0] ||
        data?.batch?.[0] ||
        "Could not save student details";
      toast(msg, "error");
    } finally {
      setSaving(false);
    }
  };

  const handleSignOut = async () => {
    await logout();
    navigate("/login", { replace: true });
  };

  return (
    <div className="min-h-screen bg-ink-50 flex items-center justify-center p-6">
      <div className="w-full max-w-lg bg-white rounded-2xl shadow-sm border border-ink-100 p-8 space-y-6">
        <div className="flex items-start justify-between gap-4">
          <div className="flex items-center gap-3">
            <div className="w-12 h-12 rounded-xl bg-brand-800 text-accent-400 flex items-center justify-center shrink-0">
              <GraduationCap size={26} />
            </div>
            <div>
              <h1 className="text-xl font-display font-bold text-ink-900">Complete Your Student Profile</h1>
              <p className="text-sm text-ink-500">
                Signed in as <span className="font-medium text-ink-700">{user?.email}</span>
              </p>
            </div>
          </div>
          <button
            type="button"
            onClick={handleSignOut}
            className="text-xs text-ink-500 hover:text-ink-800 flex items-center gap-1 px-2.5 py-1.5 rounded-lg hover:bg-ink-100"
          >
            <LogOut size={14} /> Switch
          </button>
        </div>

        <form onSubmit={submit} className="space-y-4">
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label className="label">Student ID *</label>
              <input
                className="input"
                placeholder="e.g. S2023099"
                value={studentId}
                onChange={(e) => setStudentId(e.target.value)}
                required
                autoFocus
              />
            </div>
            <div>
              <label className="label">Batch *</label>
              <select
                className="input"
                value={batchId}
                onChange={(e) => setBatchId(e.target.value)}
                required
              >
                {batches.length === 0 && <option value="">Loading batches…</option>}
                {batches.map((b) => (
                  <option key={b.id} value={b.id}>
                    {b.name} ({b.year})
                  </option>
                ))}
              </select>
            </div>
          </div>

          <div>
            <label className="label">Full Name *</label>
            <input
              className="input"
              placeholder="Your full name"
              value={fullName}
              onChange={(e) => setFullName(e.target.value)}
              required
            />
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label className="label">Department</label>
              <input
                className="input"
                value={department}
                onChange={(e) => setDepartment(e.target.value)}
              />
            </div>
            <div>
              <label className="label">Session</label>
              <input
                className="input"
                placeholder="e.g. 2023-24"
                value={session}
                onChange={(e) => setSession(e.target.value)}
              />
            </div>
          </div>

          <div>
            <label className="label">Phone Number</label>
            <input
              className="input"
              placeholder="e.g. 017XXXXXXXX"
              value={phone}
              onChange={(e) => setPhone(e.target.value)}
            />
          </div>

          <button className="btn-primary w-full" disabled={saving || !batchId}>
            {saving ? "Saving…" : "Save & Continue to Dashboard"}
          </button>
        </form>
      </div>
    </div>
  );
}
