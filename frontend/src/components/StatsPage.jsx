import React from "react";
import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer } from "recharts";
import { useStats } from "../hooks/useStats";
import SkeletonRows from "./SkeletonRows";
import styles from "./StatsPage.module.css";

export default function StatsPage() {
  const { data, loading, error } = useStats();

  if (loading) {
    return <SkeletonRows count={10} height={50} />;
  }

  if (error) {
    return (
      <div className={styles.errorBox}>
        <p className={styles.errorText}>Failed to load statistics. Is the backend running?</p>
      </div>
    );
  }

  const easyTotal = data.by_difficulty.easy.total;
  const mediumTotal = data.by_difficulty.medium.total;
  const hardTotal = data.by_difficulty.hard.total;
  const totalProblemsInDB = easyTotal + mediumTotal + hardTotal;

  const companiesStarted = data.by_company.filter(
    (c) => c.solved > 0 || c.attempted > 0
  ).length;

  const diffData = [
    {
      name: "Easy",
      Solved: data.by_difficulty.easy.solved,
      Attempted: data.by_difficulty.easy.attempted,
      Remaining: Math.max(0, easyTotal - data.by_difficulty.easy.solved - data.by_difficulty.easy.attempted)
    },
    {
      name: "Medium",
      Solved: data.by_difficulty.medium.solved,
      Attempted: data.by_difficulty.medium.attempted,
      Remaining: Math.max(0, mediumTotal - data.by_difficulty.medium.solved - data.by_difficulty.medium.attempted)
    },
    {
      name: "Hard",
      Solved: data.by_difficulty.hard.solved,
      Attempted: data.by_difficulty.hard.attempted,
      Remaining: Math.max(0, hardTotal - data.by_difficulty.hard.solved - data.by_difficulty.hard.attempted)
    }
  ];

  return (
    <div className={styles.container}>
      <h1 className={styles.pageTitle}>ANALYTICS DASHBOARD</h1>
      
      {/* SECTION 1 - SUMMARY CARDS */}
      <div className={styles.summaryGrid}>
        <div className={`${styles.card} ${styles.solvedCard}`}>
          <div className={styles.cardLabel}>TOTAL SOLVED</div>
          <div className={styles.cardVal}>{data.total_solved}</div>
          <div className={styles.cardSub}>PROBLEMS COMPLETED</div>
        </div>

        <div className={`${styles.card} ${styles.attemptedCard}`}>
          <div className={styles.cardLabel}>TOTAL ATTEMPTED</div>
          <div className={styles.cardVal}>{data.total_attempted}</div>
          <div className={styles.cardSub}>IN-PROGRESS PROBLEMS</div>
        </div>

        <div className={styles.card}>
          <div className={styles.cardLabel}>COMPANIES STARTED</div>
          <div className={styles.cardVal}>{companiesStarted}</div>
          <div className={styles.cardSub}>OF {data.by_company.length} TOTAL TARGETS</div>
        </div>

        <div className={styles.card}>
          <div className={styles.cardLabel}>TOTAL DATABASE PROBLEMS</div>
          <div className={styles.cardVal}>{totalProblemsInDB}</div>
          <div className={styles.cardSub}>DEDUPLICATED LeetCode ITEMS</div>
        </div>
      </div>

      <div className={styles.dashboardBody}>
        {/* SECTION 2 - DIFFICULTY BREAKDOWN */}
        <div className={styles.sectionCard}>
          <h2 className={styles.sectionTitle}>DIFFICULTY DISTRIBUTION</h2>
          <div className={styles.chartWrapper}>
            <ResponsiveContainer width="100%" height={180}>
              <BarChart layout="vertical" data={diffData} margin={{ left: -10, right: 10, top: 15, bottom: 5 }}>
                <XAxis type="number" stroke="var(--text-secondary)" fontSize={10} fontFamily="var(--font-mono)" />
                <YAxis dataKey="name" type="category" stroke="var(--text-secondary)" fontSize={10} fontFamily="var(--font-mono)" />
                <Tooltip
                  contentStyle={{
                    background: "var(--bg-secondary)",
                    border: "1px solid var(--border)",
                    fontFamily: "var(--font-mono)",
                    fontSize: "11px",
                    color: "var(--text-primary)"
                  }}
                />
                <Bar dataKey="Solved" stackId="a" fill="var(--green)" />
                <Bar dataKey="Attempted" stackId="a" fill="var(--amber)" />
                <Bar dataKey="Remaining" stackId="a" fill="rgba(255,255,255,0.05)" stroke="var(--border)" />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* SECTION 3 - TAG WEAKNESS TABLE */}
        <div className={styles.sectionCard}>
          <h2 className={styles.sectionTitle}>TOPIC WEAKNESS HEATMAP (WEAKEST FIRST)</h2>
          <div className={styles.tableWrapper}>
            <table className={styles.statsTable}>
              <thead>
                <tr>
                  <th>TOPIC TAG</th>
                  <th className={styles.numCol}>SOLVED</th>
                  <th className={styles.numCol}>ATTEMPTED</th>
                  <th className={styles.numCol}>TOTAL</th>
                  <th className={styles.progressCol}>PROGRESS BAR</th>
                </tr>
              </thead>
              <tbody>
                {data.by_tag.slice(0, 15).map((t) => {
                  const solvedPct = t.total > 0 ? (t.solved / t.total) * 100 : 0;
                  const attemptedPct = t.total > 0 ? (t.attempted / t.total) * 100 : 0;
                  
                  return (
                    <tr key={t.tag}>
                      <td className={styles.tagName}>{t.tag}</td>
                      <td className={`${styles.numCol} ${styles.mono}`}>{t.solved}</td>
                      <td className={`${styles.numCol} ${styles.mono}`}>{t.attempted}</td>
                      <td className={`${styles.numCol} ${styles.mono}`}>{t.total}</td>
                      <td className={styles.progressCol}>
                        <div className={styles.progressContainer}>
                          <div
                            className={`${styles.progressBar} ${styles.solvedProgress}`}
                            style={{ width: `${solvedPct}%` }}
                          />
                          <div
                            className={`${styles.progressBar} ${styles.attemptedProgress}`}
                            style={{ width: `${attemptedPct}%`, left: `${solvedPct}%` }}
                          />
                        </div>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </div>

        {/* SECTION 4 - COMPANY PROGRESS TABLE */}
        <div className={styles.sectionCard}>
          <h2 className={styles.sectionTitle}>COMPANY-WISE PREPARATION TARGETS</h2>
          <div className={styles.tableWrapper}>
            <table className={styles.statsTable}>
              <thead>
                <tr>
                  <th>COMPANY NAME</th>
                  <th className={styles.numCol}>FRACTION</th>
                  <th className={styles.numCol}>ATTEMPTED</th>
                  <th className={styles.progressCol}>COMPLETION RATE</th>
                </tr>
              </thead>
              <tbody>
                {data.by_company.map((c) => {
                  const progressPct = c.total > 0 ? ((c.solved + c.attempted) / c.total) * 100 : 0;
                  const solvedPct = c.total > 0 ? (c.solved / c.total) * 100 : 0;
                  
                  return (
                    <tr key={c.slug}>
                      <td className={styles.companyName}>{c.name}</td>
                      <td className={`${styles.numCol} ${styles.mono}`}>
                        {c.solved}/{c.total}
                      </td>
                      <td className={`${styles.numCol} ${styles.mono}`}>{c.attempted}</td>
                      <td className={styles.progressCol}>
                        <div className={styles.companyProgressWrapper}>
                          <div className={styles.progressContainer}>
                            <div
                              className={`${styles.progressBar} ${styles.solvedProgress}`}
                              style={{ width: `${solvedPct}%` }}
                            />
                            <div
                              className={`${styles.progressBar} ${styles.attemptedProgress}`}
                              style={{ width: `${progressPct - solvedPct}%`, left: `${solvedPct}%` }}
                            />
                          </div>
                          <span className={styles.percentageText}>
                            {((c.solved / c.total) * 100).toFixed(0)}%
                          </span>
                        </div>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </div>
      </div>
    </div>
  );
}
