import BrandMark from '../components/BrandMark';

function AuthLoading() {
  return (
    <main className="auth-loading-page" role="status" aria-live="polite">
      <div className="auth-loading-brand">
        <BrandMark />
        <span className="brand-wordmark">HeatGuard</span>
      </div>
      <p>Preparing your account…</p>
    </main>
  );
}

export default AuthLoading;
