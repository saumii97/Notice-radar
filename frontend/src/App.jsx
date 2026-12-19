import { useState } from "react";
import { makeT } from "./i18n";
import SubscribeForm from "./SubscribeForm";
import AppliesPage from "./AppliesPage";
import "./App.css";

export default function App() {
  const [lang, setLang] = useState(
    JSON.parse(localStorage.getItem("profile") || "{}").language || "en"
  );

  const [page, setPage] = useState("subscribe");
  const t = makeT(lang);

  return (
    <div className="app-shell">
      <header className="topbar">
        <div className="brand">
          <div className="logo">📡</div>
          <div>
            <h1>{t("appTitle")}</h1>
            <span>{t("tagline")}</span>
          </div>
        </div>

        <nav className="navigation">
          <button
            className={page === "subscribe" ? "active" : ""}
            onClick={() => setPage("subscribe")}
          >
            {t("navSubscribe")}
          </button>

          <button
            className={page === "applies" ? "active" : ""}
            onClick={() => setPage("applies")}
          >
            {t("navApplies")}
          </button>
        </nav>
      </header>

      {page === "subscribe" ? (
        <main className="main-layout">
          <section className="intro-panel">
            <span className="eyebrow">{t("eyebrow")}</span>

            <h2>
              {t("introTitle")}
              <br />
              <span>{t("introHighlight")}</span>
            </h2>

            <p className="intro-description">
              {t("introDescription")}
            </p>

            <div className="feature-list">
              {[
                ["🔔", "feature1Title", "feature1Description"],
                ["🌐", "feature2Title", "feature2Description"],
                ["📄", "feature3Title", "feature3Description"]
              ].map(([icon, title, description]) => (
                <div className="feature" key={title}>
                  <span className="feature-icon">{icon}</span>
                  <div>
                    <h3>{t(title)}</h3>
                    <p>{t(description)}</p>
                  </div>
                </div>
              ))}
            </div>

            <div className="notice-preview">
              <div className="preview-heading">
                <span className="live-dot"></span>
                {t("previewHeading")}
              </div>

              <div className="preview-content">
                <span className="notice-tag">
                  {t("noticeTag")}
                </span>

                <h3>{t("noticeTitle")}</h3>

                <p>{t("noticeDescription")}</p>

                <div className="preview-footer">
                  <span>📎 {t("sourceReference")}</span>
                  <span>↗</span>
                </div>
              </div>
            </div>
          </section>

          <section className="form-panel">
            <div className="form-heading">
              <span className="form-eyebrow">
                {t("getStarted")}
              </span>

              <h2>{t("formHeading")}</h2>
              <p>{t("formDescription")}</p>
            </div>

            <SubscribeForm
              t={t}
              lang={lang}
              setLang={setLang}
            />

            <div className="privacy-note">
              🔒 {t("privacyNote")}
            </div>
          </section>
        </main>
      ) : (
        <main className="notices-layout">
          <AppliesPage key={lang} t={t} lang={lang} />
        </main>
      )}

      <footer className="footer">
        <span>{t("appTitle")}</span>
        <span>{t("footerText")}</span>
      </footer>
    </div>
  );
}