import { useEffect, useState } from "react";

const API_URL = import.meta.env.VITE_API_URL;

export default function AppliesPage({ t, lang }) {
  const profile = JSON.parse(localStorage.getItem("profile") || "{}");
  const district = profile.district || "Delhi";

  const [notices, setNotices] = useState([]);
  const [state, setState] = useState("loading"); // loading | ready | error

  useEffect(() => {
    async function load() {
      try {
        if (!API_URL) {
          setState("ready");
          return;
        }
        const topic = encodeURIComponent(`SCHOOL#${district}`);
        const res = await fetch(`${API_URL}/notices?topic=${topic}&history=1`);
        if (!res.ok) throw new Error("Request failed");
        setNotices(await res.json());
        setState("ready");
      } catch (e) {
        console.error(e);
        setState("error");
      }
    }
    load();
  }, [district]);

  if (state === "loading") return <div className="card">{t("loading")}</div>;
  if (state === "error") return <div className="card err">{t("loadError")}</div>;

  if (notices.length === 0) {
    return (
      <div className="card">
        <span className="form-eyebrow">{t("appliesTitle")}</span>
        <h2>{t("appliesTitle")}</h2>
        <p>{t("appliesDescription")}</p>
        <div className="notice-placeholder">
          <span>📄</span>
          <h3>{t("noNoticesTitle")}</h3>
          <p>{t("noNoticesDescription")}</p>
        </div>
      </div>
    );
  }

  return (
    <div className="list">
      <h2>{t("appliesTitle")}</h2>

      {notices.map((n, i) => {
        const summary =
          lang === "hi"
            ? n.summary_hi || n.summary_en
            : n.summary_en || n.summary_hi;

        return (
          <div className="card" key={`${n.pk}-${n.sk || i}`}>
            <h3>{n.title}</h3>
            <p>{summary}</p>

            <p className="notice-meta">
              {t("effective")}: {n.effective_from || "-"} → {n.effective_to || "-"}
            </p>

            <p className="notice-meta">
              📄 {t("source")}
              {n.source_page ? `, ${t("page")} ${n.source_page}` : ""}
            </p>
          </div>
        );
      })}
    </div>
  );
}