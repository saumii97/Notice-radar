import { useEffect, useState } from "react";
import { noticesForClass, rangesText } from "./notices";
import { ruleHi, sourceLabel } from "./hindi";

const API_URL = import.meta.env.VITE_API_URL;

function NoticeCard({ n, t, lang }) {
  const title =
    lang === "hi"
      ? ruleHi(n) || n.title || n.rule
      : n.title || n.rule;
  const summary =
    lang === "hi"
      ? n.summary_hi || n.summary_en
      : n.summary_en || n.summary_hi;

  return (
    <div className="card">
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
          {t("appliesTo")}: {rangesText(n.class_ranges, lang)}
        </p>
      )}

      <p className="notice-meta">
        📄 {t("source")}: {sourceLabel(n.file_name, lang)}
        {n.source_page ? `, ${t("page")} ${n.source_page}` : ""}
      </p>
    </div>
  );
}

export default function AppliesPage({ t, lang }) {
  const profile = JSON.parse(localStorage.getItem("profile") || "{}");
  const district = profile.district || "Delhi";

  const [all, setAll] = useState([]);
  const [state, setState] = useState("loading"); // loading | ready | error
  const [showEarlier, setShowEarlier] = useState(false);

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

  // newest first, already filtered by class, date and replacement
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

  const [latest, ...earlier] = notices;

  return (
    <div className="list">
      <h2>{t("appliesTitle")}</h2>

      <NoticeCard n={latest} t={t} lang={lang} />

      {earlier.length > 0 && (
        <>
          <button
            type="button"
            className="link-button"
            onClick={() => setShowEarlier((v) => !v)}
          >
            {showEarlier
              ? t("hideEarlier")
              : `${t("showEarlier")} (${earlier.length})`}
          </button>

          {showEarlier &&
            earlier.map((n, i) => (
              <NoticeCard
                key={`${n.file_name || n.pk}-${n.sk || i}`}
                n={n}
                t={t}
                lang={lang}
              />
            ))}
        </>
      )}
    </div>
  );
}