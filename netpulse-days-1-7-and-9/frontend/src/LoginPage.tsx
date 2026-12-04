import { useState, type FormEvent } from "react";

interface LoginPageProps {
  onLogin: (username: string, password: string) => Promise<void>;
}

function LoginPage({ onLogin }: LoginPageProps) {
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setLoading(true);
    setError(null);
    try {
      await onLogin(username.trim(), password);
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Unable to sign in. Try again.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <main className="login-shell">
      <section className="login-card" aria-labelledby="login-title">
        <a className="login-brand" href="#login-title" aria-label="NetPulse sign in">
          <span className="brand-mark" aria-hidden="true"><span /><span /><span /></span>
          <span>netpulse</span>
        </a>
        <p className="eyebrow">NETWORK OPERATIONS</p>
        <h1 id="login-title">Welcome back</h1>
        <p className="login-subtitle">Sign in to monitor your network inventory.</p>
        <form onSubmit={handleSubmit}>
          <label htmlFor="login-username">Username</label>
          <input
            id="login-username"
            name="username"
            autoComplete="username"
            value={username}
            onChange={(event) => setUsername(event.target.value)}
            required
            maxLength={150}
            autoFocus
          />
          <label htmlFor="login-password">Password</label>
          <div className="password-control">
            <input
              id="login-password"
              name="password"
              type={showPassword ? "text" : "password"}
              autoComplete="current-password"
              value={password}
              onChange={(event) => setPassword(event.target.value)}
              required
              maxLength={1024}
            />
            <button
              type="button"
              className="password-toggle"
              aria-label={showPassword ? "Hide password" : "Show password"}
              aria-pressed={showPassword}
              onClick={() => setShowPassword((visible) => !visible)}
            >
              {showPassword ? "Hide" : "Show"}
            </button>
          </div>
          {error && <p className="login-error" role="alert">{error}</p>}
          <button className="button primary-button login-submit" type="submit" disabled={loading}>
            {loading ? "Signing in…" : "Sign in"}
          </button>
        </form>
        <p className="login-footnote">Secure access for your NetPulse workspace</p>
      </section>
    </main>
  );
}

export default LoginPage;
