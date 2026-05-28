import React from "react";
import { Clock, CheckCircle } from "lucide-react";
import { useAttemptStore } from "../store/attemptStore";
import { saveAttempt } from "../api";
import styles from "./StatusBadge.module.css";

const CYCLE = { todo: "attempted", attempted: "solved", solved: "todo" };

export default function StatusBadge({ problemId }) {
  const { state, dispatch } = useAttemptStore();
  const current = state.attempts[problemId] ?? "todo";

  const handleClick = async (e) => {
    e.stopPropagation(); // Avoid triggering any row selection
    const next = CYCLE[current];
    const prev = current;
    
    // Dispatch optimistic update
    dispatch({ type: "SET_ATTEMPT", problem_id: problemId, status: next });
    
    try {
      await saveAttempt(problemId, next);
    } catch (err) {
      // Revert on error
      dispatch({ type: "SET_ATTEMPT", problem_id: problemId, status: prev });
    }
  };

  const getBadgeDetails = () => {
    switch (current) {
      case "attempted":
        return {
          className: styles.attempted,
          text: "Attempted",
          icon: <Clock size={12} />
        };
      case "solved":
        return {
          className: styles.solved,
          text: "Solved",
          icon: <CheckCircle size={12} />
        };
      default:
        return {
          className: styles.todo,
          text: "Todo",
          icon: null
        };
    }
  };

  const badge = getBadgeDetails();

  return (
    <button
      onClick={handleClick}
      className={`${styles.badge} ${badge.className}`}
      title="Click to cycle status (or select row and press 'S')"
    >
      {badge.icon}
      <span>{badge.text}</span>
    </button>
  );
}
