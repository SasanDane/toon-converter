import React from "react";
import ReactDOM from "react-dom/client";
import "@/index.css";
import App from "@/App";
import posthog from "posthog-js";

// Initialize PostHog only if environment variables are defined
if (process.env.REACT_APP_POSTHOG_KEY && process.env.REACT_APP_POSTHOG_HOST) {
  posthog.init(process.env.REACT_APP_POSTHOG_KEY, {
    api_host: process.env.REACT_APP_POSTHOG_HOST,
  });

  // Optional: Disable PostHog in development mode
  if (process.env.NODE_ENV === 'development') {
    posthog.opt_out_capturing();
  }
} else {
  console.warn('PostHog environment variables are not defined. Analytics will not be initialized.');
}

const root = ReactDOM.createRoot(document.getElementById("root"));
root.render(
  <React.StrictMode>
    <App />
  </React.StrictMode>,
);
