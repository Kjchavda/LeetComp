import React, { useState, useEffect, useRef } from "react";
import { useVirtualizer } from "@tanstack/react-virtual";
import { Lock, ArrowUpDown, ArrowUp, ArrowDown } from "lucide-react";
import { useAttemptStore } from "../store/attemptStore";
import { saveAttempt } from "../api";
import DifficultyBadge from "./DifficultyBadge";
import StatusBadge from "./StatusBadge";
import TagChip from "./TagChip";
import SkeletonRows from "./SkeletonRows";
import styles from "./ProblemTable.module.css";

export default function ProblemTable({
  problems = [],
  loading = false,
  error = null,
  refetchProblems,
  onClearFilters
}) {
  const { state, dispatch } = useAttemptStore();
  const parentRef = useRef(null);
  const focusedIdx = useRef(-1);

  const [sortCol, setSortCol] = useState(null); // 'lc_id', 'frequency_pct'
  const [sortDir, setSortDir] = useState(null); // 'asc', 'desc', null

  // Auto-reset focus index on problem list changes
  useEffect(() => {
    focusedIdx.current = -1;
    // Clear any previous focus rings in DOM
    if (parentRef.current) {
      const active = parentRef.current.querySelector('[data-focused="true"]');
      if (active) active.removeAttribute("data-focused");
    }
  }, [problems]);

  // Sort cycles: null -> asc -> desc -> null
  const handleSort = (col) => {
    if (sortCol !== col) {
      setSortCol(col);
      setSortDir("asc");
    } else if (sortDir === "asc") {
      setSortDir("desc");
    } else if (sortDir === "desc") {
      setSortCol(null);
      setSortDir(null);
    }
  };

  const sortedProblems = React.useMemo(() => {
    if (!sortCol || !sortDir) return problems;

    return [...problems].sort((a, b) => {
      let aVal = a[sortCol] ?? 0;
      let bVal = b[sortCol] ?? 0;

      if (typeof aVal === "string") {
        return sortDir === "asc"
          ? aVal.localeCompare(bVal)
          : bVal.localeCompare(aVal);
      }
      return sortDir === "asc" ? aVal - bVal : bVal - aVal;
    });
  }, [problems, sortCol, sortDir]);

  // Virtualizer Setup - 52px row height estimate
  const virtualizer = useVirtualizer({
    count: sortedProblems.length,
    getScrollElement: () => parentRef.current,
    estimateSize: () => 52,
    overscan: 10
  });

  const virtualItems = virtualizer.getVirtualItems();
  const totalHeight = virtualizer.getTotalSize();

  // Keyboard navigation & S key status toggler
  const handleKeyDown = async (e) => {
    if (sortedProblems.length === 0) return;

    if (e.key === "ArrowDown") {
      e.preventDefault();
      const newIdx = Math.min(focusedIdx.current + 1, sortedProblems.length - 1);
      updateFocus(newIdx);
    } else if (e.key === "ArrowUp") {
      e.preventDefault();
      const newIdx = Math.max(focusedIdx.current - 1, 0);
      updateFocus(newIdx);
    } else if (e.key === "s" || e.key === "S") {
      e.preventDefault();
      if (focusedIdx.current >= 0 && focusedIdx.current < sortedProblems.length) {
        const problem = sortedProblems[focusedIdx.current];
        const CYCLE = { todo: "attempted", attempted: "solved", solved: "todo" };
        const currentStatus = state.attempts[problem.id] ?? "todo";
        const nextStatus = CYCLE[currentStatus];
        const prevStatus = currentStatus;

        dispatch({ type: "SET_ATTEMPT", problem_id: problem.id, status: nextStatus });
        try {
          await saveAttempt(problem.id, nextStatus);
        } catch {
          dispatch({ type: "SET_ATTEMPT", problem_id: problem.id, status: prevStatus });
        }
      }
    }
  };

  const updateFocus = (newIdx) => {
    focusedIdx.current = newIdx;

    // Apply focus rings via direct DOM manipulation to maintain virtualization performance
    if (parentRef.current) {
      const rows = parentRef.current.querySelectorAll("[data-row-index]");
      rows.forEach((row) => {
        const idx = parseInt(row.getAttribute("data-row-index"), 10);
        if (idx === newIdx) {
          row.setAttribute("data-focused", "true");
        } else {
          row.removeAttribute("data-focused");
        }
      });
    }

    // Scroll virtual row into view
    virtualizer.scrollToIndex(newIdx, { align: "auto" });
  };

  // Determine if we should show the Companies column
  const showCompaniesColumn = problems.length > 0 && problems[0].companies !== undefined;

  const renderSortIndicator = (col) => {
    if (sortCol !== col) return <ArrowUpDown size={12} className={styles.sortIcon} />;
    if (sortDir === "asc") return <ArrowUp size={12} className={`${styles.sortIcon} ${styles.sortActive}`} />;
    return <ArrowDown size={12} className={`${styles.sortIcon} ${styles.sortActive}`} />;
  };

  if (loading) {
    return <SkeletonRows count={12} height={52} />;
  }

  if (error) {
    return (
      <div className={styles.centerBox}>
        <p className={styles.errorText}>Failed to load problems. Is the backend running?</p>
        {refetchProblems && (
          <button onClick={refetchProblems} className={styles.retryBtn}>
            RETRY CONNECTION
          </button>
        )}
      </div>
    );
  }

  if (sortedProblems.length === 0) {
    return (
      <div className={styles.centerBox}>
        <p className={styles.emptyText}>No problems match your filters.</p>
        {onClearFilters && (
          <button onClick={onClearFilters} className={styles.retryBtn}>
            CLEAR FILTERS
          </button>
        )}
      </div>
    );
  }

  return (
    <div className={styles.wrapper}>
      {/* Table Head (Outside parentRef scroll container so it stays fixed) */}
      <div className={styles.tableHead}>
        <div className={`${styles.th} ${styles.colId}`} onClick={() => handleSort("lc_id")}>
          <span>#</span>
          {renderSortIndicator("lc_id")}
          {sortCol === "lc_id" && <span className={styles.underline} />}
        </div>
        <div className={`${styles.th} ${styles.colTitle}`}>TITLE</div>
        <div className={`${styles.th} ${styles.colDifficulty}`}>DIFFICULTY</div>
        <div className={`${styles.th} ${styles.colTags}`}>TAGS</div>
        <div className={`${styles.th} ${styles.colFrequency}`} onClick={() => handleSort("frequency_pct")}>
          <span>FREQ %</span>
          {renderSortIndicator("frequency_pct")}
          {sortCol === "frequency_pct" && <span className={styles.underline} />}
        </div>
        {showCompaniesColumn && <div className={`${styles.th} ${styles.colCompanies}`}>COMPANIES</div>}
        <div className={`${styles.th} ${styles.colStatus}`}>STATUS</div>
      </div>

      {/* Table Scroll Container */}
      <div
        ref={parentRef}
        className={styles.tableContainer}
        onKeyDown={handleKeyDown}
        tabIndex={0}
      >
        <div className={styles.tableBody} style={{ height: `${totalHeight}px` }}>
          {virtualItems.map((virtualItem) => {
            const problem = sortedProblems[virtualItem.index];
            const isPremium = problem.is_premium;
            const isFocused = focusedIdx.current === virtualItem.index;

            return (
              <div
                key={virtualItem.key}
                data-row-index={virtualItem.index}
                data-focused={isFocused ? "true" : undefined}
                className={`${styles.row} ${isPremium ? styles.rowPremium : ""}`}
                style={{
                  height: `${virtualItem.size}px`,
                  transform: `translateY(${virtualItem.start}px)`
                }}
              >
                <div className={`${styles.td} ${styles.colId} ${styles.mono}`}>
                  {problem.lc_id || "-"}
                </div>

                <div className={`${styles.td} ${styles.colTitle}`}>
                  {isPremium && <Lock size={12} className={styles.premiumLock} />}
                  <a
                    href={`https://leetcode.com/problems/${problem.slug}/`}
                    target="_blank"
                    rel="noreferrer"
                    className={styles.titleLink}
                    onClick={(e) => e.stopPropagation()}
                  >
                    {problem.title}
                  </a>
                </div>

                <div className={`${styles.td} ${styles.colDifficulty}`}>
                  <DifficultyBadge difficulty={problem.difficulty} />
                </div>

                <div className={`${styles.td} ${styles.colTags}`}>
                  {problem.tags && problem.tags.slice(0, 3).map((tag) => (
                    <TagChip key={tag} tag={tag} />
                  ))}
                  {problem.tags && problem.tags.length > 3 && (
                    <span className={styles.tagOverflow}>+{problem.tags.length - 3}</span>
                  )}
                </div>

                <div className={`${styles.td} ${styles.colFrequency} ${styles.mono}`}>
                  {problem.frequency_pct.toFixed(1)}%
                </div>

                {showCompaniesColumn && (
                  <div className={`${styles.td} ${styles.colCompanies}`}>
                    {problem.companies && problem.companies.slice(0, 2).map((comp) => (
                      <span key={comp} className={styles.companySlugChip}>
                        {comp}
                      </span>
                    ))}
                    {problem.companies && problem.companies.length > 2 && (
                      <span className={styles.companyOverflow}>+{problem.companies.length - 2}</span>
                    )}
                  </div>
                )}

                <div className={`${styles.td} ${styles.colStatus}`}>
                  <StatusBadge problemId={problem.id} />
                </div>
              </div>
            );
          })}
        </div>
      </div>

      {/* Helpful Status cycle info footer */}
      <div className={styles.footerTip}>
        <span>💡 Click any status badge directly, or select a row and press <kbd className={styles.kbd}>S</kbd> to cycle status (Todo → Attempted → Solved)</span>
      </div>
    </div>
  );
}
