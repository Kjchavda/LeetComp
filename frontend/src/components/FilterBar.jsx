import React, { useState, useEffect, useRef } from "react";
import { X, ChevronDown, Check } from "lucide-react";
import { useAttemptStore } from "../store/attemptStore";
import styles from "./FilterBar.module.css";

const DIFFICULTIES = ["Easy", "Medium", "Hard"];
const STATUSES = ["Todo", "Attempted", "Solved"];

export default function FilterBar({
  problems = [],
  onFilterChange,
  globalSearch = ""
}) {
  const { state } = useAttemptStore();
  const [selectedDifficulties, setSelectedDifficulties] = useState([]);
  const [selectedStatuses, setSelectedStatuses] = useState([]);
  const [selectedTags, setSelectedTags] = useState([]);
  const [tagSearch, setTagSearch] = useState("");
  const [isTagDropdownOpen, setIsTagDropdownOpen] = useState(false);
  const dropdownRef = useRef(null);

  // Close dropdown on click outside
  useEffect(() => {
    function handleClickOutside(event) {
      if (dropdownRef.current && !dropdownRef.current.contains(event.target)) {
        setIsTagDropdownOpen(false);
      }
    }
    document.addEventListener("mousedown", handleClickOutside);
    return () => document.removeEventListener("mousedown", handleClickOutside);
  }, []);

  // Compute all unique tags from current problem set
  const uniqueTags = React.useMemo(() => {
    const tagsSet = new Set();
    problems.forEach((p) => {
      if (p.tags) {
        p.tags.forEach((t) => tagsSet.add(t));
      }
    });
    return sorted(Array.from(tagsSet));
  }, [problems]);

  // Helper sort function
  function sorted(arr) {
    return [...arr].sort();
  }

  // Filter logic runs whenever problems, selected filters, or globalSearch updates
  useEffect(() => {
    let filtered = [...problems];

    // 1. Difficulty filter (AND within status/tags, OR within same category)
    if (selectedDifficulties.length > 0) {
      filtered = filtered.filter((p) =>
        selectedDifficulties.some(
          (d) => d.toLowerCase() === p.difficulty.toLowerCase()
        )
      );
    }

    // 2. Status filter
    if (selectedStatuses.length > 0) {
      filtered = filtered.filter((p) => {
        const attemptStatus = state.attempts[p.id] ?? "todo";
        return selectedStatuses.some(
          (s) => s.toLowerCase() === attemptStatus.toLowerCase()
        );
      });
    }

    // 3. Tags filter (AND logic: problem must contain ALL selected tags)
    if (selectedTags.length > 0) {
      filtered = filtered.filter((p) =>
        selectedTags.every((t) => p.tags && p.tags.includes(t))
      );
    }

    // 4. Global Search (Title or ID or Tags search)
    if (globalSearch) {
      const searchLower = globalSearch.toLowerCase();
      filtered = filtered.filter(
        (p) =>
          p.title.toLowerCase().includes(searchLower) ||
          p.slug.toLowerCase().includes(searchLower) ||
          (p.lc_id && String(p.lc_id).includes(searchLower)) ||
          (p.tags && p.tags.some((t) => t.toLowerCase().includes(searchLower)))
      );
    }

    onFilterChange(filtered);
  }, [
    problems,
    selectedDifficulties,
    selectedStatuses,
    selectedTags,
    globalSearch,
    state.attempts,
    onFilterChange
  ]);

  const toggleDifficulty = (diff) => {
    setSelectedDifficulties((prev) =>
      prev.includes(diff) ? prev.filter((d) => d !== diff) : [...prev, diff]
    );
  };

  const toggleStatus = (status) => {
    setSelectedStatuses((prev) =>
      prev.includes(status) ? prev.filter((s) => s !== status) : [...prev, status]
    );
  };

  const toggleTag = (tag) => {
    setSelectedTags((prev) =>
      prev.includes(tag) ? prev.filter((t) => t !== tag) : [...prev, tag]
    );
  };

  const clearAllFilters = () => {
    setSelectedDifficulties([]);
    setSelectedStatuses([]);
    setSelectedTags([]);
    setTagSearch("");
  };

  const hasActiveFilters =
    selectedDifficulties.length > 0 ||
    selectedStatuses.length > 0 ||
    selectedTags.length > 0;

  const filteredTagsForDropdown = uniqueTags.filter((t) =>
    t.toLowerCase().includes(tagSearch.toLowerCase())
  );

  return (
    <div className={styles.filterbar}>
      <div className={styles.filterGroup}>
        <span className={styles.label}>DIFFICULTY:</span>
        <button
          onClick={() => setSelectedDifficulties([])}
          className={`${styles.chip} ${selectedDifficulties.length === 0 ? styles.activeChip : ""}`}
        >
          All
        </button>
        {DIFFICULTIES.map((d) => {
          const active = selectedDifficulties.includes(d);
          return (
            <button
              key={d}
              onClick={() => toggleDifficulty(d)}
              className={`${styles.chip} ${active ? styles.activeChip : ""} ${
                d === "Easy" ? styles.easy : d === "Medium" ? styles.medium : styles.hard
              }`}
            >
              {d}
            </button>
          );
        })}
      </div>

      <div className={styles.filterGroup}>
        <span className={styles.label}>STATUS:</span>
        <button
          onClick={() => setSelectedStatuses([])}
          className={`${styles.chip} ${selectedStatuses.length === 0 ? styles.activeChip : ""}`}
        >
          All
        </button>
        {STATUSES.map((s) => {
          const active = selectedStatuses.includes(s);
          return (
            <button
              key={s}
              onClick={() => toggleStatus(s)}
              className={`${styles.chip} ${active ? styles.activeChip : ""}`}
            >
              {s}
            </button>
          );
        })}
      </div>

      <div className={styles.filterGroup} ref={dropdownRef}>
        <span className={styles.label}>TAGS:</span>
        <div className={styles.dropdownContainer}>
          <button
            onClick={() => setIsTagDropdownOpen(!isTagDropdownOpen)}
            className={styles.dropdownBtn}
          >
            <span>Select Tags</span>
            <ChevronDown size={14} />
          </button>
          
          {isTagDropdownOpen && (
            <div className={styles.dropdown}>
              <input
                type="text"
                placeholder="Search tags..."
                value={tagSearch}
                onChange={(e) => setTagSearch(e.target.value)}
                className={styles.dropdownInput}
              />
              <div className={styles.dropdownList}>
                {filteredTagsForDropdown.length === 0 ? (
                  <div className={styles.dropdownEmpty}>No tags found</div>
                ) : (
                  filteredTagsForDropdown.map((tag) => {
                    const isSelected = selectedTags.includes(tag);
                    return (
                      <div
                        key={tag}
                        onClick={() => toggleTag(tag)}
                        className={`${styles.dropdownItem} ${
                          isSelected ? styles.dropdownItemActive : ""
                        }`}
                      >
                        <div className={styles.checkbox}>
                          {isSelected && <Check size={10} />}
                        </div>
                        <span>{tag}</span>
                      </div>
                    );
                  })
                )}
              </div>
            </div>
          )}
        </div>
      </div>

      {hasActiveFilters && (
        <button onClick={clearAllFilters} className={styles.clearBtn}>
          <X size={12} />
          <span>Clear Filters</span>
        </button>
      )}

      {selectedTags.length > 0 && (
        <div className={styles.activeTags}>
          {selectedTags.map((tag) => (
            <span key={tag} className={styles.tagChip}>
              <span>{tag}</span>
              <X size={10} onClick={() => toggleTag(tag)} className={styles.removeTag} />
            </span>
          ))}
        </div>
      )}
    </div>
  );
}
