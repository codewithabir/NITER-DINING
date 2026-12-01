import { Link } from "react-router-dom";
export default function NotFound() {
  return (
    <div className="min-h-[60vh] flex flex-col items-center justify-center text-center">
      <div className="text-7xl font-display font-extrabold text-brand-700">404</div>
      <p className="text-ink-500 mt-2">Page not found</p>
      <Link to="/" className="btn-primary mt-6">Go home</Link>
    </div>
  );
}
