import React, { useState } from "react";
import { useNavigate } from "react-router-dom";
import { ChevronLeft, ChevronRight } from "lucide-react";
import SkeletonRows from "./SkeletonRows";
import styles from "./Sidebar.module.css";

export default function Sidebar({
  companies = [],
  activeSlug = "",
  collapsed = false,
  toggleCollapse,
  loading = false,
  mobileOpen = false,
  setMobileOpen
}) {
  const [search, setSearch] = useState("");
  const navigate = useNavigate();

  const handleRowClick = (slug) => {
    navigate(`/company/${slug}`);
    if (setMobileOpen) {
      setMobileOpen(false); // Close on mobile click
    }
  };

  const filteredCompanies = companies.filter((c) =>
    c.name.toLowerCase().includes(search.toLowerCase())
  );

  return (
    <div
      className={`${styles.sidebar} ${collapsed ? styles.collapsed : ""} ${
        mobileOpen ? styles.mobileOpen : ""
      }`}
    >
      <div className={styles.header}>
        {!collapsed && <span className={styles.title}>COMPANIES</span>}
        <button onClick={toggleCollapse} className={styles.collapseBtn}>
          {collapsed ? <ChevronRight size={16} /> : <ChevronLeft size={16} />}
        </button>
      </div>

      {!collapsed && (
        <>
          <input
            type="text"
            placeholder="Search company..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            className={styles.searchInput}
          />

          <div className={styles.list}>
            {loading ? (
              <SkeletonRows count={8} height={42} />
            ) : (
              <>
                {!search && (
                  <div
                    onClick={() => handleRowClick("all")}
                    className={`${styles.companyRow} ${
                      activeSlug === "all" || !activeSlug ? styles.companyRowActive : ""
                    }`}
                  >
                    <div className={styles.rowTop}>
                      <span className={styles.companyName}>All Problems</span>
                    </div>
                    <div className={styles.progressBarTrack}>
                      <div
                        className={styles.progressBarFill}
                        style={{
                          width: `${
                            companies.reduce((acc, curr) => acc + (curr.total || 0), 0) > 0
                              ? ((companies.reduce((acc, curr) => acc + (curr.solved || 0), 0) +
                                  companies.reduce((acc, curr) => acc + (curr.attempted || 0), 0)) /
                                  companies.reduce((acc, curr) => acc + (curr.total || 0), 0)) *
                                100
                              : 0
                          }%`
                        }}
                      />
                    </div>
                    <span className={styles.fraction}>
                      {companies.reduce((acc, curr) => acc + (curr.solved || 0), 0)}/
                      {companies.reduce((acc, curr) => acc + (curr.total || 0), 0)} solved
                    </span>
                  </div>
                )}

                {filteredCompanies.length === 0 ? (
                  <div className={styles.empty}>No companies found</div>
                ) : (
                  filteredCompanies.map((c) => {
                    const total = c.total || 0;
                    const solved = c.solved || 0;
                    const attempted = c.attempted || 0;
                    const progress = total > 0 ? (solved + attempted) / total : 0;
                    const isActive = activeSlug === c.slug;

                    return (
                      <div
                        key={c.slug}
                        onClick={() => handleRowClick(c.slug)}
                        className={`${styles.companyRow} ${
                          isActive ? styles.companyRowActive : ""
                        }`}
                      >
                        <div className={styles.rowTop}>
                          <span className={styles.companyName}>{c.name}</span>
                        </div>
                        <div className={styles.progressBarTrack}>
                          <div
                            className={styles.progressBarFill}
                            style={{ width: `${progress * 100}%` }}
                          />
                        </div>
                        <span className={styles.fraction}>
                          {solved}/{total} solved
                        </span>
                      </div>
                    );
                  })
                )}
              </>
            )}
          </div>
        </>
      )}
    </div>
  );
}
