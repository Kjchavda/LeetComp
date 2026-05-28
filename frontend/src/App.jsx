import React, { useState, useEffect } from "react";
import { Routes, Route, Navigate, useLocation, useParams, useNavigate } from "react-router-dom";
import { useAttemptStore } from "./store/attemptStore";
import { fetchCompanies } from "./api";
import LandingPage from "./components/LandingPage";
import TopBar from "./components/TopBar";
import Sidebar from "./components/Sidebar";
import CompanyPage from "./components/CompanyPage";
import GlobalView from "./components/GlobalView";
import StatsPage from "./components/StatsPage";
import styles from "./App.module.css";

// Module-level in-memory variable to track redirect path across unmounts
let savedPath = null;

export default function App() {
  const { state } = useAttemptStore();
  const location = useLocation();
  const navigate = useNavigate();

  // Sidebar collapse & mobile menu states
  const [sidebarCollapsed, setSidebarCollapsed] = useState(false);
  const [sidebarMobileOpen, setSidebarMobileOpen] = useState(false);

  // Global search input state (debounced in TopBar, applied in FilterBar)
  const [globalSearch, setGlobalSearch] = useState("");

  // Companies list state
  const [companies, setCompanies] = useState([]);
  const [companiesLoading, setCompaniesLoading] = useState(false);

  // In-memory redirection interceptor
  useEffect(() => {
    if (state.loggedOut && location.pathname !== "/" && location.pathname !== "/login") {
      savedPath = location.pathname;
    }
  }, [state.loggedOut, location.pathname]);

  // Navigate to saved path once user logs in successfully
  useEffect(() => {
    if (!state.loggedOut && savedPath) {
      const target = savedPath;
      savedPath = null; // Clear to prevent loops
      navigate(target, { replace: true });
    }
  }, [state.loggedOut, navigate]);

  useEffect(() => {
    if (state.loggedOut) return;
    setCompaniesLoading(true);
    fetchCompanies()
      .then((data) => {
        setCompanies(data);
      })
      .catch((err) => {
        console.error("Failed to fetch companies:", err);
      })
      .finally(() => {
        setCompaniesLoading(false);
      });
  }, [state.loggedOut, state.attempts]); // Refresh companies list on login or solve attempts so progress counters update live!

  // If logged out, render ONLY the LandingPage
  if (state.loggedOut) {
    return <LandingPage />;
  }

  // Parse active company slug from location
  const pathParts = location.pathname.split("/");
  const companySlug = pathParts[1] === "company" ? pathParts[2] : "";

  // Lookup active company details
  const activeCompany = companies.find((c) => c.slug === companySlug) || null;

  const toggleSidebar = () => {
    setSidebarCollapsed(!sidebarCollapsed);
  };

  const toggleMobileSidebar = () => {
    setSidebarMobileOpen(!sidebarMobileOpen);
  };

  // Determine grid template columns dynamically
  const shellStyle = {
    gridTemplateColumns: location.pathname === "/stats"
      ? "0 1fr"
      : (sidebarCollapsed ? "40px 1fr" : "var(--sidebar-width) 1fr")
  };

  return (
    <div className={styles.shell} style={shellStyle}>
      {/* Top sticky bar */}
      <div className={styles.topbar}>
        <TopBar
          activeCompany={activeCompany || (companySlug === "all" ? { slug: "all", name: "All Problems", total: companies.reduce((acc, curr) => acc + curr.total, 0), solved: Object.values(state.attempts).filter(s => s === "solved").length } : null)}
          companySlug={companySlug}
          globalSearch={globalSearch}
          setGlobalSearch={setGlobalSearch}
          onMenuToggle={toggleMobileSidebar}
        />
      </div>

      {/* Collapsible sidebar */}
      {location.pathname !== "/stats" && (
        <div className={styles.sidebar}>
          <Sidebar
            companies={companies}
            activeSlug={companySlug}
            collapsed={sidebarCollapsed}
            toggleCollapse={toggleSidebar}
            loading={companiesLoading}
            mobileOpen={sidebarMobileOpen}
            setMobileOpen={setSidebarMobileOpen}
          />
        </div>
      )}

      {/* Content area */}
      <main className={styles.main}>
        {state.loading ? (
          <div className={styles.loadingSpinner}>CONNECTING TO LEETCOMP SECURE HUB...</div>
        ) : (
          <Routes>
            {/* Redirect / to /company/all */}
            <Route path="/" element={<Navigate to="/company/all" replace />} />
            
            {/* If company/:slug is 'all', render GlobalView. Otherwise render CompanyPage */}
            <Route
              path="/company/:slug"
              element={
                <CompanySlugWrapper
                  globalSearch={globalSearch}
                  setGlobalSearch={setGlobalSearch}
                />
              }
            />
            
            {/* Global Deduplicated View */}
            <Route
              path="/global"
              element={
                <GlobalView
                  globalSearch={globalSearch}
                  setGlobalSearch={setGlobalSearch}
                />
              }
            />
            
            {/* Stats dashboard */}
            <Route path="/stats" element={<StatsPage />} />
            
            {/* Fallback to /company/all */}
            <Route path="*" element={<Navigate to="/company/all" replace />} />
          </Routes>
        )}
      </main>
    </div>
  );
}

// Small helper component to wrap route slug parameter checks
function CompanySlugWrapper({ globalSearch, setGlobalSearch }) {
  const { slug } = useParams();
  if (slug === "all") {
    return <GlobalView globalSearch={globalSearch} setGlobalSearch={setGlobalSearch} />;
  }
  return <CompanyPage globalSearch={globalSearch} setGlobalSearch={setGlobalSearch} />;
}
