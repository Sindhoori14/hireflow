import { Routes, Route, Link } from 'react-router-dom';
import { Briefcase, Sparkles, ShieldCheck } from 'lucide-react';

function LandingPage() {
  return (
    <div className="min-h-screen bg-gradient-to-b from-white to-slate-50">
      <header className="border-b border-slate-200 bg-white/80 backdrop-blur">
        <div className="mx-auto flex max-w-6xl items-center justify-between px-6 py-4">
          <Link to="/" className="flex items-center gap-2 text-lg font-bold text-slate-900">
            <Briefcase className="h-5 w-5 text-brand-600" />
            HireFlow
          </Link>
          <nav className="flex items-center gap-4 text-sm font-medium text-slate-600">
            <Link to="/jobs" className="hover:text-slate-900">Jobs</Link>
            <Link to="/login" className="hover:text-slate-900">Sign in</Link>
            <Link
              to="/register"
              className="rounded-lg bg-brand-600 px-4 py-2 text-white hover:bg-brand-700"
            >
              Get started
            </Link>
          </nav>
        </div>
      </header>
      <main className="mx-auto max-w-6xl px-6 py-20">
        <div className="max-w-2xl">
          <span className="inline-flex items-center gap-1.5 rounded-full bg-brand-50 px-3 py-1 text-xs font-semibold text-brand-700">
            <Sparkles className="h-3.5 w-3.5" />
            Explainable AI Recruitment
          </span>
          <h1 className="mt-6 text-4xl font-bold tracking-tight text-slate-900 sm:text-5xl">
            Hire faster with transparent, bias-aware candidate matching.
          </h1>
          <p className="mt-4 text-lg text-slate-600">
            Multi-tenant applicant tracking, structured resume intelligence, explainable
            skill-and-experience matching, and collaborative interview scorecards in one platform.
          </p>
          <div className="mt-8 flex flex-wrap gap-3">
            <Link
              to="/jobs"
              className="rounded-lg bg-brand-600 px-5 py-2.5 text-sm font-semibold text-white hover:bg-brand-700"
            >
              Browse open roles
            </Link>
            <Link
              to="/register"
              className="rounded-lg border border-slate-300 bg-white px-5 py-2.5 text-sm font-semibold text-slate-700 hover:bg-slate-50"
            >
              Create candidate account
            </Link>
          </div>
          <div className="mt-12 grid gap-6 sm:grid-cols-3">
            <div className="rounded-xl border border-slate-200 bg-white p-5">
              <Sparkles className="h-5 w-5 text-brand-600" />
              <h2 className="mt-3 font-semibold text-slate-900">Explainable Matching</h2>
              <p className="mt-1 text-sm text-slate-600">
                Breakdown of matched skills, missing requirements, and experience fit.
              </p>
            </div>
            <div className="rounded-xl border border-slate-200 bg-white p-5">
              <Briefcase className="h-5 w-5 text-brand-600" />
              <h2 className="mt-3 font-semibold text-slate-900">Structured Pipeline</h2>
              <p className="mt-1 text-sm text-slate-600">
                Move candidates smoothly from application to offer with scorecards.
              </p>
            </div>
            <div className="rounded-xl border border-slate-200 bg-white p-5">
              <ShieldCheck className="h-5 w-5 text-brand-600" />
              <h2 className="mt-3 font-semibold text-slate-900">Tenant Isolated</h2>
              <p className="mt-1 text-sm text-slate-600">
                RBAC, audit logs, and strict organization-level data boundaries.
              </p>
            </div>
          </div>
        </div>
      </main>
    </div>
  );
}

export default function App() {
  return (
    <Routes>
      <Route path="/" element={<LandingPage />} />
      <Route path="*" element={<LandingPage />} />
    </Routes>
  );
}
