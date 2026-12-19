import en from "./en.json";
import hi from "./hi.json";

const dictionaries = { en, hi };

export function makeT(lang) {
  const dict = dictionaries[lang] || en;
  return (key) => dict[key] || en[key] || key;
}