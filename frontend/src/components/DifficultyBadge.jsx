import React from "react";
import styles from "./DifficultyBadge.module.css";

export default function DifficultyBadge({ difficulty }) {
  const diff = (difficulty || "").toLowerCase();
  
  const getDifficultyClass = () => {
    switch (diff) {
      case "easy":
        return styles.easy;
      case "medium":
        return styles.medium;
      case "hard":
        return styles.hard;
      default:
        return "";
    }
  };

  return (
    <span className={`${styles.badge} ${getDifficultyClass()}`}>
      {difficulty}
    </span>
  );
}
