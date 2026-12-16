import React from "react";
import { createRoot } from "react-dom/client";
import App from "./App";
import { AdminPage } from "./components/AdminPage";
import { applyTheme, initialTheme } from "./hooks/useTheme";
import "./styles.css";

applyTheme(initialTheme()); // before first paint: no light flash in dark mode

// Two pages, no router needed: /admin (add phones, verify listings) and the
// price page. The hosting serves index.html for /admin (SPA fallback).
const isAdmin = window.location.pathname.replace(/\/+$/, "") === "/admin";

createRoot(document.getElementById("root")!).render(
  <React.StrictMode>{isAdmin ? <AdminPage /> : <App />}</React.StrictMode>);
