import React from "react";
import ReactDOM from "react-dom/client";
import "@/index.css";
import App from "@/App";
import AdminMenu from "@/AdminMenu";

const root = ReactDOM.createRoot(document.getElementById("root"));
root.render(
  <React.StrictMode>
    {window.location.pathname.startsWith("/admin") ? <AdminMenu /> : <App />}
  </React.StrictMode>,
);
