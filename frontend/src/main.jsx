import React from "react";
import ReactDOM from "react-dom/client";
import { registerSW } from "virtual:pwa-register";
import App from "./App.jsx";
import "./styles/index.css";

const updateSW = registerSW({
  onNeedRefresh() {
    if (window.confirm("A newer version of RESQ-AI is available. Reload now?")) {
      updateSW(true);
    }
  },
  onOfflineReady() {
    // App shell precached for offline view
  },
});

ReactDOM.createRoot(document.getElementById("root")).render(
  <React.StrictMode>
    <App />
  </React.StrictMode>
);
