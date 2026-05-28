import React, { useState } from "react";
import { login, signup } from "../api";
import styles from "./LandingPage.module.css";

// CSS-animated Spinner inside the submit buttons
function Spinner() {
  return <div className={styles.spinner} />;
}

export default function LandingPage() {
  const [tab, setTab] = useState("login"); // 'login' | 'signup'
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");

  // Validation / loading states
  const [submitting, setSubmitting] = useState(false);
  const [emailError, setEmailError] = useState("");
  const [passwordError, setPasswordError] = useState("");
  const [confirmError, setConfirmError] = useState("");
  const [apiError, setApiError] = useState("");

  const resetErrors = () => {
    setEmailError("");
    setPasswordError("");
    setConfirmError("");
    setApiError("");
  };

  const validateEmail = (val) => {
    const regex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
    return regex.test(val);
  };

  const handleLogin = async () => {
    resetErrors();
    if (!email) {
      setEmailError("Email is required.");
      return;
    }
    if (!password) {
      setPasswordError("Password is required.");
      return;
    }

    setSubmitting(true);
    try {
      await login(email, password);
      // Success: reload the page to refresh authentication state
      window.location.reload();
    } catch (err) {
      if (err.status === 401 || err.status === 400) {
        setApiError("Invalid email or password.");
      } else {
        setApiError("Something went wrong. Try again.");
      }
    } finally {
      setSubmitting(false);
    }
  };

  const handleSignup = async () => {
    resetErrors();
    let hasError = false;

    if (!email) {
      setEmailError("Email is required.");
      hasError = true;
    } else if (!validateEmail(email)) {
      setEmailError("Please enter a valid email address.");
      hasError = true;
    }

    if (!password) {
      setPasswordError("Password is required.");
      hasError = true;
    } else if (password.length < 8) {
      setPasswordError("Password must be at least 8 characters.");
      hasError = true;
    }

    if (password !== confirmPassword) {
      setConfirmError("Passwords do not match.");
      hasError = true;
    }

    if (hasError) return;

    setSubmitting(true);
    try {
      // 1. Sign up the user
      await signup(email, password);

      // 2. Success signup -> immediately log them in
      await login(email, password);

      // 3. Success login -> reload the app
      window.location.reload();
    } catch (err) {
      // Decode body error if possible
      setApiError(err.message || "Failed to create account. Email may already be in use.");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className={styles.page}>
      {/* Left: Hero Section */}
      <div className={styles.hero}>
        <h1 className={styles.wordmark}>
          Leet<span className={styles.wordmarkAccent}>Comp</span>
        </h1>
        <p className={styles.tagline}>
          A refined tracker for company-wise LeetCode preparation.
        </p>
      </div>

      {/* Right: Tabbed Auth Card */}
      <div className={styles.card}>
        <div className={styles.tabs}>
          <button
            onClick={() => {
              setTab("login");
              resetErrors();
            }}
            className={`${styles.tab} ${tab === "login" ? styles.tabActive : ""}`}
          >
            LOGIN
          </button>
          <button
            onClick={() => {
              setTab("signup");
              resetErrors();
            }}
            className={`${styles.tab} ${tab === "signup" ? styles.tabActive : ""}`}
          >
            SIGNUP
          </button>
        </div>

        {tab === "login" ? (
          // LOGIN FORM
          <div>
            <div className={styles.field}>
              <label htmlFor="login-email" className={styles.label}>EMAIL ADDRESS</label>
              <input
                id="login-email"
                type="email"
                placeholder="you@example.com"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                className={`${styles.input} ${emailError ? styles.inputError : ""}`}
                disabled={submitting}
              />
              {emailError && <span className={styles.errorText}>{emailError}</span>}
            </div>

            <div className={styles.field}>
              <label htmlFor="login-password" className={styles.label}>PASSWORD</label>
              <input
                id="login-password"
                type="password"
                placeholder="••••••••"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                className={`${styles.input} ${passwordError ? styles.inputError : ""}`}
                disabled={submitting}
              />
              {passwordError && <span className={styles.errorText}>{passwordError}</span>}
            </div>

            <button
              onClick={handleLogin}
              disabled={submitting}
              className={styles.submitButton}
            >
              {submitting ? <Spinner /> : "SIGN IN"}
            </button>
          </div>
        ) : (
          // SIGNUP FORM
          <div>
            <div className={styles.field}>
              <label htmlFor="signup-email" className={styles.label}>EMAIL ADDRESS</label>
              <input
                id="signup-email"
                type="email"
                placeholder="you@example.com"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                className={`${styles.input} ${emailError ? styles.inputError : ""}`}
                disabled={submitting}
              />
              {emailError && <span className={styles.errorText}>{emailError}</span>}
            </div>

            <div className={styles.field}>
              <label htmlFor="signup-password" className={styles.label}>PASSWORD (8+ CHARACTERS)</label>
              <input
                id="signup-password"
                type="password"
                placeholder="••••••••"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                className={`${styles.input} ${passwordError ? styles.inputError : ""}`}
                disabled={submitting}
              />
              {passwordError && <span className={styles.errorText}>{passwordError}</span>}
            </div>

            <div className={styles.field}>
              <label htmlFor="signup-confirm" className={styles.label}>CONFIRM PASSWORD</label>
              <input
                id="signup-confirm"
                type="password"
                placeholder="••••••••"
                value={confirmPassword}
                onChange={(e) => setConfirmPassword(e.target.value)}
                className={`${styles.input} ${confirmError ? styles.inputError : ""}`}
                disabled={submitting}
              />
              {confirmError && <span className={styles.errorText}>{confirmError}</span>}
            </div>

            <button
              onClick={handleSignup}
              disabled={submitting}
              className={styles.submitButton}
            >
              {submitting ? <Spinner /> : "CREATE ACCOUNT"}
            </button>
          </div>
        )}

        {apiError && <div className={styles.formError}>{apiError}</div>}
      </div>
    </div>
  );
}
