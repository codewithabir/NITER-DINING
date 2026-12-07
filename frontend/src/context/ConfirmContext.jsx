import { createContext, useCallback, useContext, useRef, useState } from "react";
import { AlertTriangle } from "lucide-react";

const ConfirmContext = createContext(null);

/**
 * Promise-based confirmation dialog.
 * Usage: const confirm = useConfirm();
 *        if (!(await confirm({ title, message, confirmLabel, danger: true }))) return;
 * Optional `requireReason: true` shows a text box; the promise then resolves to the reason string.
 */
export function ConfirmProvider({ children }) {
  const [options, setOptions] = useState(null);
  const [reason, setReason] = useState("");
  const resolverRef = useRef(null);

  const confirm = useCallback((opts) => {
    setReason(opts.defaultReason || "");
    setOptions(opts);
    return new Promise((resolve) => {
      resolverRef.current = resolve;
    });
  }, []);

  const close = (value) => {
    resolverRef.current?.(value);
    resolverRef.current = null;
    setOptions(null);
  };

  const handleConfirm = () => {
    if (options.requireReason) {
      if (!reason.trim()) return;
      close(reason.trim());
    } else {
      close(true);
    }
  };

  return (
    <ConfirmContext.Provider value={confirm}>
      {children}
      {options && (
        <div className="fixed inset-0 z-[60] flex items-center justify-center p-4">
          <div className="fixed inset-0 bg-slate-900/50" onClick={() => close(false)} />
          <div
            role="alertdialog"
            aria-modal="true"
            className="relative z-10 w-full max-w-md rounded-2xl bg-white shadow-xl border border-slate-200 p-6"
          >
            <div className="flex items-start gap-3">
              <div
                className={`h-10 w-10 shrink-0 rounded-xl flex items-center justify-center ${
                  options.danger ? "bg-rose-50 text-rose-600" : "bg-amber-50 text-amber-600"
                }`}
              >
                <AlertTriangle className="h-5 w-5" />
              </div>
              <div className="flex-1">
                <h3 className="text-base font-bold text-slate-900">{options.title}</h3>
                {options.message && (
                  <p className="mt-1 text-sm text-slate-600">{options.message}</p>
                )}
              </div>
            </div>

            {options.requireReason && (
              <textarea
                autoFocus
                rows={3}
                value={reason}
                onChange={(e) => setReason(e.target.value)}
                placeholder={options.reasonPlaceholder || "Enter a reason..."}
                className="input-field mt-4"
              />
            )}

            <div className="mt-6 flex justify-end gap-2">
              <button type="button" onClick={() => close(false)} className="btn-secondary">
                Cancel
              </button>
              <button
                type="button"
                onClick={handleConfirm}
                disabled={options.requireReason && !reason.trim()}
                className={
                  options.danger
                    ? "inline-flex items-center justify-center gap-2 rounded-lg bg-rose-600 px-4 py-2.5 text-sm font-semibold text-white hover:bg-rose-700 disabled:opacity-50"
                    : "btn-primary"
                }
              >
                {options.confirmLabel || "Confirm"}
              </button>
            </div>
          </div>
        </div>
      )}
    </ConfirmContext.Provider>
  );
}

export function useConfirm() {
  const ctx = useContext(ConfirmContext);
  if (!ctx) throw new Error("useConfirm must be used inside ConfirmProvider");
  return ctx;
}
