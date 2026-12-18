export default function AppliesPage({ t }) {
  return (
    <div className="card">
      <span className="form-eyebrow">
        {t("appliesTitle")}
      </span>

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