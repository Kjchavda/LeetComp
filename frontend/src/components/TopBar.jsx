import React, { useState, useEffect, useRef } from "react";
import { useNavigate, useLocation } from "react-router-dom";
import { BarChart2, Globe, LogOut, Menu, Search } from "lucide-react";
import { logout } from "../api";
import { useAttemptStore } from "../store/attemptStore";
import styles from "./TopBar.module.css";

export default function TopBar({
  activeCompany = null,
  companySlug = "",
  globalSearch = "",
  setGlobalSearch,
  onMenuToggle
}) {
  const navigate = useNavigate();
  const location = useLocation();
  const { state } = useAttemptStore();
  const [localSearch, setLocalSearch] = useState(globalSearch);
  const debounceRef = useRef(null);

  // Sync local search state with prop if updated elsewhere
  useEffect(() => {
    setLocalSearch(globalSearch);
  }, [globalSearch]);

  const handleSearchChange = (e) => {
    const val = e.target.value;
    setLocalSearch(val);
    
    if (debounceRef.current) {
      clearTimeout(debounceRef.current);
    }
    
    debounceRef.current = setTimeout(() => {
      setGlobalSearch(val);
    }, 300);
  };

  const handleLogout = async () => {
    try {
      await logout();
      window.location.reload();
    } catch (err) {
      console.error("Logout failed:", err);
    }
  };

  // Calculate live counts from store
  const getLiveProgress = () => {
    if (!state.attempts) return { solved: 0, total: 0 };
    
    if (companySlug === "all" || !activeCompany) {
      const total = activeCompany ? activeCompany.total : 0;
      const solved = Object.values(state.attempts).filter(s => s === "solved").length;
      return { solved, total };
    } else {
      return {
        solved: activeCompany.solved || 0,
        total: activeCompany.total || 0
      };
    }
  };

  const { solved, total } = getLiveProgress();
  const companyNameDisplay = activeCompany ? activeCompany.name : (companySlug === "all" ? "All Problems" : "");

  return (
    <div className={styles.topbar}>
      <div className={styles.left}>
        <button onClick={onMenuToggle} className={styles.menuBtn}>
          <Menu size={18} />
        </button>
        <span className={styles.wordmark} onClick={() => navigate("/")}>
          Leet<span className={styles.wordmarkAccent}>Comp</span>
        </span>
      </div>

      <div className={styles.center}>
        {companyNameDisplay && (
          <span className={styles.progress}>
            [<span className={styles.progressCount}>{solved}</span>/
            <span className={styles.progressCount}>{total}</span>] {companyNameDisplay.toUpperCase()}
          </span>
        )}
      </div>

      <div className={styles.right}>
        <div className={styles.searchContainer}>
          <Search size={14} className={styles.searchIcon} />
          <input
            type="text"
            placeholder="Global search..."
            value={localSearch}
            onChange={handleSearchChange}
            className={styles.searchInput}
          />
        </div>

        <button
          onClick={() => navigate("/global")}
          className={`${styles.iconButton} ${location.pathname === "/global" ? styles.active : ""}`}
          title="Global Deduplicated View"
        >
          <Globe size={16} />
        </button>

        <button
          onClick={() => navigate("/stats")}
          className={`${styles.iconButton} ${location.pathname === "/stats" ? styles.active : ""}`}
          title="Dashboard Analytics"
        >
          <BarChart2 size={16} />
        </button>

        <button
          onClick={handleLogout}
          className={styles.logoutBtn}
          title="Sign Out"
        >
          <LogOut size={16} />
        </button>
      </div>
    </div>
  );
}
