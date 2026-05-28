import React, { createContext, useContext, useReducer, useEffect } from "react";
import { fetchAttempts } from "../api";

const AttemptContext = createContext(null);

const initialState = { attempts: {}, loading: true, loggedOut: false };

function reducer(state, action) {
  switch (action.type) {
    case "BULK_LOAD": {
      const attempts = {};
      for (const { problem_id, status } of action.payload) {
        attempts[problem_id] = status;
      }
      return { ...state, attempts, loading: false };
    }
    case "SET_ATTEMPT": {
      const attempts = { ...state.attempts };
      if (action.status === "todo") {
        delete attempts[action.problem_id];
      } else {
        attempts[action.problem_id] = action.status;
      }
      return { ...state, attempts };
    }
    case "SET_LOGGED_OUT":
      return { ...state, loading: false, loggedOut: true };
    default:
      return state;
  }
}

export function AttemptProvider({ children }) {
  const [state, dispatch] = useReducer(reducer, initialState);

  useEffect(() => {
    fetchAttempts()
      .then((data) => dispatch({ type: "BULK_LOAD", payload: data }))
      .catch((err) => {
        console.error("Connection state check failed:", err);
        // Route to landing page on either 401 Unauthorized or network connection errors
        dispatch({ type: "SET_LOGGED_OUT" });
      });
  }, []);

  return React.createElement(
    AttemptContext.Provider,
    { value: { state, dispatch } },
    children
  );
}

export const useAttemptStore = () => useContext(AttemptContext);
