import { Suspense, lazy } from 'react';
import { Routes, Route, Link } from 'react-router-dom';
import { Briefcase, Sparkles, ShieldCheck } from 'lucide-react';
import { Layout } from './components/Layout';
import { ErrorBoundary } from './components/ErrorBoundary';
import { JobsPage } from './pages/JobsPage';
import { LoginPage, RegisterPage } from './pages/AuthPages';

const JobDetailPage = lazy(() =>
  import('./pages/JobDetailPage').then((m) => ({ default: m.JobDetailPage })),
);
const MyApplicationsPage = lazy(() =>
  import('./pages/MyApplicationsPage').then((m) => ({ default: m.MyApplicationsPage })),
);
const PipelineBoardPage = lazy(() =>
  import('./pages/PipelineBoardPage').then((m) => ({ default: m.PipelineBoardPage })),
);
const AnalyticsDashboardPage = lazy(() =>
  import('./pages/AnalyticsDashboardPage').then((m) => ({ default: m.AnalyticsDashboardPage })),
);
const DashboardPage = lazy(() =>
  import('./pages/DashboardPage').then((m) => ({ default: m.DashboardPage })),
);
const NotificationsPage = lazy(() =>
  import('./pages/NotificationsPage').then((m) => ({ default: m.NotificationsPage })),
);
const InterviewsPage = lazy(() =>
  import('./pages/InterviewsPage').then((m) => ({ default: m.InterviewsPage })),
);
const RecommendationsPage = lazy(() =>
  import('./pages/RecommendationsPage').then((m) => ({ default: m.RecommendationsPage })),
);
const CandidateDiscoveryPage = lazy(() =>
  import('./pages/CandidateDiscoveryPage').then((m) => ({ default: m.CandidateDiscoveryPage })),
);
const OperationsPage = lazy(() =>
  import('./pages/OperationsPage').then((m) => ({ default: m.OperationsPage })),
);

function PageFallback() {
  return (
    <div className="h-32 animate-pulse rounded-xl border border-slate-200 bg-white" role="status">
      <span className="sr-only">Loading page...</span>
    </div>
  );
}

function LandingPage() {
  return (
    <div className="py-10">
      <div className="max-w-2xl">
        <span className="inline-flex items-center gap-1.5 rounded-full bg-brand-50 px-3 py-1 text-xs font-semibold text-brand-700">
          <Sparkles className="h-3.5 w-3.5" aria-hidden="true" />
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
          <Link to="/jobs" className="rounded-lg bg-brand-600 px-5 py-2.5 text-sm font-semibold text-white hover:bg-brand-700">
            Browse open roles
          </Link>
          <Link to="/register" className="rounded-lg border border-slate-300 bg-white px-5 py-2.5 text-sm font-semibold text-slate-700 hover:bg-slate-50">
            Create candidate account
          </Link>
        </div>
        <div className="mt-12 grid gap-6 sm:grid-cols-3">
          <div className="rounded-xl border border-slate-200 bg-white p-5">
            <Sparkles className="h-5 w-5 text-brand-600" aria-hidden="true" />
            <h2 className="mt-3 font-semibold text-slate-900">Explainable Matching</h2>
            <p className="mt-1 text-sm text-slate-600">Matched skills, missing requirements, and experience fit.</p>
          </div>
          <div className="rounded-xl border border-slate-200 bg-white p-5">
            <Briefcase className="h-5 w-5 text-brand-600" aria-hidden="true" />
            <h2 className="mt-3 font-semibold text-slate-900">Structured Pipeline</h2>
            <p className="mt-1 text-sm text-slate-600">Kanban stages, interviews, and team scorecards.</p>
          </div>
          <div className="rounded-xl border border-slate-200 bg-white p-5">
            <ShieldCheck className="h-5 w-5 text-brand-600" aria-hidden="true" />
            <h2 className="mt-3 font-semibold text-slate-900">Tenant Isolated</h2>
            <p className="mt-1 text-sm text-slate-600">RBAC, audit logs, and strict organization boundaries.</p>
          </div>
        </div>
      </div>
    </div>
  );
}

export default function App() {
  return (
    <ErrorBoundary>
      <Suspense fallback={<PageFallback />}>
        <Routes>
          <Route element={<Layout />}>
            <Route path="/" element={<LandingPage />} />
            <Route path="/jobs" element={<JobsPage />} />
            <Route path="/jobs/:jobId" element={<JobDetailPage />} />
            <Route path="/jobs/:jobId/pipeline" element={<PipelineBoardPage />} />
            <Route path="/applications" element={<MyApplicationsPage />} />
            <Route path="/recommendations" element={<RecommendationsPage />} />
            <Route path="/interviews" element={<InterviewsPage />} />
            <Route path="/notifications" element={<NotificationsPage />} />
            <Route path="/analytics" element={<AnalyticsDashboardPage />} />
            <Route path="/discovery" element={<CandidateDiscoveryPage />} />
            <Route path="/operations" element={<OperationsPage />} />
            <Route path="/login" element={<LoginPage />} />
            <Route path="/register" element={<RegisterPage />} />
            <Route path="/dashboard" element={<DashboardPage />} />
            <Route path="*" element={<LandingPage />} />
          </Route>
        </Routes>
      </Suspense>
    </ErrorBoundary>
  );
}
