import React, { useState, useEffect } from "react";
import { useParams } from "react-router-dom";
import { useProblems } from "../hooks/useProblems";
import FilterBar from "./FilterBar";
import ProblemTable from "./ProblemTable";
import styles from "./CompanyPage.module.css";

export default function CompanyPage({ globalSearch = "", setGlobalSearch }) {
  const { slug } = useParams();
  const { data: problems, loading, error } = useProblems(slug);
  const [filteredProblems, setFilteredProblems] = useState([]);

  // Reset local filtered state when changing slug
  useEffect(() => {
    setFilteredProblems([]);
  }, [slug]);

  return (
    <div className={styles.container}>
      <FilterBar
        problems={problems || []}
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
