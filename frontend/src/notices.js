const ORDER = [
  "Nursery", "LKG", "UKG",
  "I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X", "XI", "XII",
];

const HI_NAMES = { Nursery: "नर्सरी", LKG: "एलकेजी", UKG: "यूकेजी" };

// "5" or 5 or "Class 5" -> "V", "Nursery" -> "Nursery"
export function childLabel(value) {
  const s = String(value ?? "").replace(/^Class\s*/i, "").trim();
  if (/^\d+$/.test(s)) return ORDER[2 + Number(s)] || s;
  return s;
}

function inRanges(ranges, label) {
  if (!ranges || ranges.length === 0) return true;
  const i = ORDER.indexOf(label);
  if (i === -1) return true;
  return ranges.some(
    (r) => i >= ORDER.indexOf(r.from) && i <= ORDER.indexOf(r.to)
  );
}

export function isInEffect(n, today = new Date().toISOString().slice(0, 10)) {
  const from = n.effective_from || "0000-01-01";
  const to = n.effective_to || "9999-12-31";
  return today >= from && today <= to;
}

function className(x, lang) {
  return lang === "hi" ? HI_NAMES[x] || x : x;
}

export function rangesText(ranges, lang = "en") {
  return (ranges || [])
    .map((r) =>
      r.from === r.to
        ? className(r.from, lang)
        : `${className(r.from, lang)}–${className(r.to, lang)}`
    )
    .join(", ");
}

// Notices that apply to this child's class today and are not replaced for it
export function noticesForClass(all, classValue) {
  const label = childLabel(classValue);

  const visible = all.filter((n) => {
    if (!inRanges(n.class_ranges, label)) return false;
    if (!isInEffect(n)) return false;

    const replaced = all.some((m) =>
      (m.supersedes || []).some((s) => {
        const name = typeof s === "string" ? s : s.file_name;
        const onlyFor = typeof s === "string" ? null : s.only_for_classes;
        return name === n.file_name && (!onlyFor || inRanges(onlyFor, label));
      })
    );
    return !replaced;
  });

  return visible.sort((a, b) =>
    (b.issued_on || "").localeCompare(a.issued_on || "")
  );
}