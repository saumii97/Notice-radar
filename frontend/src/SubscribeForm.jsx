import { useState } from "react";

const API_URL = import.meta.env.VITE_API_URL;

export default function SubscribeForm({ t, lang, setLang }) {
  const [form, setForm] = useState({
    district: "Delhi",
    classLevel: 5,
    language: lang,
    email: "",
  });
  const [status, setStatus] = useState("idle"); // idle | saving | success | error
  const [errorKey, setErrorKey] = useState("");

  function update(field, value) {
    setForm((f) => ({ ...f, [field]: value }));
  }

  function changeLanguage(value) {
    update("language", value);
    setLang(value);
  }

  async function handleSubmit(e) {
    e.preventDefault();

    if (!/^\S+@\S+\.\S+$/.test(form.email)) {
      setStatus("error");
      setErrorKey("errorEmail");
      return;
    }

    setStatus("saving");
    const profile = { ...form, classLevel: Number(form.classLevel) };

    try {
      localStorage.setItem("profile", JSON.stringify(profile));

      if (API_URL) {
        const res = await fetch(`${API_URL}/subscribe`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(profile),
        });
        if (!res.ok) throw new Error("Request failed");
      }
      setStatus("success");
    } catch (err) {
      console.error(err);
      setStatus("error");
      setErrorKey("errorGeneric");
    }
  }

  return (
    <form className="card" onSubmit={handleSubmit}>
      <h2>{t("subscribeTitle")}</h2>

      <label>
        {t("district")}
        <select value={form.district} disabled>
          <option>Delhi</option>
        </select>
      </label>

      <label>
        {t("classLabel")}
        <select
          value={form.classLevel}
          onChange={(e) => update("classLevel", e.target.value)}
        >
          {Array.from({ length: 12 }, (_, i) => i + 1).map((c) => (
            <option key={c} value={c}>
              {t("classOption")} {c}
            </option>
          ))}
        </select>
      </label>

      <label>
        {t("language")}
        <select
          value={form.language}
          onChange={(e) => changeLanguage(e.target.value)}
        >
          <option value="en">English</option>
          <option value="hi">हिन्दी</option>
        </select>
      </label>

      <label>
        {t("email")}
        <input
          type="email"
          value={form.email}
          onChange={(e) => update("email", e.target.value)}
          placeholder="name@example.com"
          required
        />
      </label>

      <button type="submit" disabled={status === "saving"}>
        {status === "saving" ? t("saving") : t("subscribe")}
      </button>

      {status === "success" && <p className="ok">{t("success")}</p>}
      {status === "error" && <p className="err">{t(errorKey)}</p>}
    </form>
  );
}