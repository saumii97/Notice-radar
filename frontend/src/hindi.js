// Hindi fallback for notices whose data has no Hindi text yet.
// Keyed by the notice's file_name. Used only when title_hi / rule_hi is missing.
const RULE_HI = {
  "doe_27-01-23_winter-break":
    "शैक्षणिक सत्र 2023-24 के लिए शीतकालीन अवकाश",
  "doe_06-12-23_rescheduled_winter-break":
    "खराब वायु गुणवत्ता के कारण 9-18 नवंबर 2023 को अवकाश का एक हिस्सा पहले ही दिया जा चुका है, इसलिए शेष शीतकालीन अवकाश 1-6 जनवरी 2024 को निर्धारित किया गया",
  "doe_14-11-24_closure":
    "पाँचवीं कक्षा तक की भौतिक कक्षाएँ अगले आदेश तक बंद; कक्षाएँ ऑनलाइन जारी रहेंगी",
  "doe_17-11-24_closure":
    "नर्सरी से नौवीं और ग्यारहवीं कक्षा की भौतिक कक्षाएँ अगले आदेश तक बंद",
  "doe_18-11-24_closure":
    "सभी छात्रों की भौतिक कक्षाएँ अगले आदेश तक बंद",
  "doe_25-11-24_hybrid":
    "सभी छात्रों के लिए कक्षाएँ अगले आदेश तक हाइब्रिड मोड में चलेंगी",
  "doe_04-12-24_winter-break":
    "शैक्षणिक सत्र 2025-26 के लिए शीतकालीन अवकाश",
  "doe_05-12-24_resumption":
    "सभी छात्रों के लिए भौतिक कक्षाएँ फिर से शुरू; पहले के बंद और हाइब्रिड आदेश रद्द",
  "doe_16-12-24_hybrid":
    "पाँचवीं कक्षा तक हाइब्रिड कक्षाएँ चलेंगी",
  "doe_15-12-25_closure":
    "प्रदूषण के कारण पाँचवीं कक्षा तक के स्कूल बंद",
};

// Hindi text from the data if present, else the lookup above, else undefined
export function ruleHi(n) {
  return n.title_hi || n.rule_hi || RULE_HI[n.file_name];
}

// "doe_05-12-24_resumption" -> "शिक्षा निदेशालय परिपत्र, 05-12-2024 (doe_05-12-24_resumption)"
export function sourceLabel(fileName, lang) {
  if (!fileName) return "-";
  const m = fileName.match(/^doe_(\d{2})-(\d{2})-(\d{2})/);
  if (!m) return fileName;
  const date = `${m[1]}-${m[2]}-20${m[3]}`;
  const name = lang === "hi" ? "शिक्षा निदेशालय परिपत्र" : "DoE circular";
  return `${name}, ${date} (${fileName})`;
}