import React from "react";
import styles from "./SkeletonRows.module.css";

export default function SkeletonRows({ count = 5, height = 48 }) {
  const rows = Array.from({ length: count });
  return (
    <div className={styles.container}>
      {rows.map((_, i) => (
        <div
          key={i}
          className={styles.skeleton}
          style={{ height: `${height}px` }}
        />
      ))}
    </div>
  );
}
