import React from "react";
import styles from "./TagChip.module.css";

export default function TagChip({ tag }) {
  return <span className={styles.chip}>{tag}</span>;
}
