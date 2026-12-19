import { useEffect, useState } from "react";
import mockNotices from "./mock/notices.json";
import { noticesForClass, rangesText } from "./notices";


const API_URL = import.meta.env.VITE_API_URL;
const USE_MOCK = import.meta.env.VITE_USE_MOCK === "true";

export default function AppliesPage({ t, lang }) {
  const profile = JSON.parse(localStorage.getItem("profile") || "{}");
  const district = profile.district || "Delhi";

  const [all, setAll] = useState([]);
  const [state, setState] = useState("loading"); // loading | ready | error

  useEffect(() => {
    async function load() {
      try {
        if (USE_MOCK) {
          setAll(mockNotices);
          setState("ready");
          return;
        }
        if (!API_URL) {
          setState("ready");
          return;
        }
        const topic = encodeURIComponent(`SCHOOL#${district}`);
        const res = await fetch(`${API_URL}/notices?topic=${topic}`);
        if (!res.ok) throw new Error("Request failed");
        setAll(await res.json());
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

  const notices = noticesForClass(all, profile.classLevel);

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
        const title = n.title || n.rule;
        const summary =
          lang === "hi"
            ? n.summary_hi || n.summary_en || n.rule
            : n.summary_en || n.summary_hi || n.rule;

        return (
          <div className="card" key={`${n.file_name || n.pk}-${n.sk || i}`}>
            <h3>{title}</h3>
            {summary && summary !== title && <p>{summary}</p>}

            {n.supersedes && n.supersedes.length > 0 && (
              <span className="badge">{t("replacesOlder")}</span>
            )}

            <p className="notice-meta">
              {t("effective")}: {n.effective_from || "-"} →{" "}
              {n.effective_to || t("untilFurther")}
            </p>

            {n.class_ranges && (
              <p className="notice-meta">
                {t("appliesTo")}: {rangesText(n.class_ranges)}
              </p>
            )}

            <p className="notice-meta">
              📄 {t("source")}: {n.file_name || "-"}
              {n.source_page ? `, ${t("page")} ${n.source_page}` : ""}
            </p>
          </div>
        );
      })}
    </div>
  );
}