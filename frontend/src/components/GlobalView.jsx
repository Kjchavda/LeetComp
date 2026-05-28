import React, { useState } from "react";
import { useProblems } from "../hooks/useProblems";
import FilterBar from "./FilterBar";
import ProblemTable from "./ProblemTable";
import styles from "./GlobalView.module.css";

export default function GlobalView({ globalSearch = "", setGlobalSearch }) {
  const { data: problems, loading, error } = useProblems("all");
  const [filteredProblems, setFilteredProblems] = useState([]);

  // Default sorting of global list is by frequency_pct DESC
  const sortedBaseProblems = React.useMemo(() => {
    if (!problems) return [];
    return [...problems].sort((a, b) => b.frequency_pct - a.frequency_pct);
  }, [problems]);

  return (
    <div className={styles.container}>
      <FilterBar
        problems={sortedBaseProblems}
        onFilterChange={setFilteredProblems}
        globalSearch={globalSearch}
      />
      <div className={styles.tableWrapper}>
        <ProblemTable
          problems={filteredProblems}
          loading={loading}
          error={error}
          onClearFilters={() => setGlobalSearch("")}
        />
      </div>
    </div>
  );
}
