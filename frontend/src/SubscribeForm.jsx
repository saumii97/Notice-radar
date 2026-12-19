import { useState } from "react";

const API_URL = import.meta.env.VITE_API_URL;

const classOptions = [
  { value: "Nursery", labelKey: "nursery" },
  { value: "LKG", labelKey: "lkg" },
  { value: "UKG", labelKey: "ukg" },
  ...Array.from({ length: 12 }, (_, i) => ({
    value: String(i + 1),
    classNumber: i + 1,
  })),
];

export default function SubscribeForm({ t, lang, setLang }) {
  const savedProfile = JSON.parse(localStorage.getItem("profile") || "{}");

  const [form, setForm] = useState({
    district: savedProfile.district || "Delhi",
    classLevel: String(savedProfile.classLevel || "5"),
    language: lang || "en",
    email: savedProfile.email || "",
  });

  const [status, setStatus] = useState("idle"); // idle | saving | success | error
  const [errorKey, setErrorKey] = useState("");

  function update(field, value) {
    setForm((previous) => ({
      ...previous,
      [field]: value,
    }));

    setStatus("idle");
    setErrorKey("");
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

    // Saved locally so the app remembers the profile
    const profile = {
      ...form,
      classLevel: /^\d+$/.test(form.classLevel)
        ? Number(form.classLevel)
        : form.classLevel,
    };

    // The backend expects "Class 5", "Nursery", "LKG" or "UKG"
    const childClass = /^\d+$/.test(form.classLevel)
      ? `Class ${form.classLevel}`
      : form.classLevel;

    try {
      localStorage.setItem("profile", JSON.stringify(profile));

      if (API_URL) {
        const response = await fetch(`${API_URL}/subscribe`, {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
          },
          body: JSON.stringify({
            email: form.email.trim(),
            district: form.district,
            child_class: childClass,
            language: form.language,
          }),
        });

        if (!response.ok) {
          throw new Error("Subscription request failed");
        }
      }

      setStatus("success");
    } catch (error) {
      console.error("Subscription error:", error);
      setStatus("error");
      setErrorKey("errorGeneric");
    }
  }

  return (
    <form className="card" onSubmit={handleSubmit}>
      <h2>{t("subscribeTitle")}</h2>

      {/* District */}
      <label>
        {t("district")}
        <select value={form.district} disabled>
          <option value="Delhi">{lang === "hi" ? "दिल्ली" : "Delhi"}</option>
        </select>
      </label>

      {/* Class selection */}
      <label>
        {t("classLabel")}
        <select
          value={form.classLevel}
          onChange={(e) => update("classLevel", e.target.value)}
          required
        >
          {classOptions.map((item) => (
            <option key={item.value} value={item.value}>
              {item.labelKey
                ? t(item.labelKey)
                : `${t("classOption")} ${item.classNumber}`}
            </option>
          ))}
        </select>
      </label>

      {/* Language selection */}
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

      {/* Email */}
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

      {/* Submit */}
      <button type="submit" disabled={status === "saving"}>
        {status === "saving" ? t("saving") : t("subscribe")}
      </button>

      {/* Success and error messages */}
      {status === "success" && <p className="ok">{t("success")}</p>}
      {status === "error" && <p className="err">{t(errorKey)}</p>}
    </form>
  );
}