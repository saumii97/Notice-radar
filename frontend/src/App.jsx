import { useState } from "react";
import { makeT } from "./i18n";
import SubscribeForm from "./SubscribeForm";
import "./App.css";

export default function App() {
  const [lang, setLang] = useState(
    JSON.parse(localStorage.getItem("profile") || "{}").language || "en"
  );
  const t = makeT(lang);

  return (
    <div className="container">
      <header>
        <div className="brand">
          <div className="logo">📡</div>
          <h1>{t("appTitle")}</h1>
        </div>
        <p>{t("tagline")}</p>
      </header>

      <SubscribeForm t={t} lang={lang} setLang={setLang} />
    </div>
  );
}