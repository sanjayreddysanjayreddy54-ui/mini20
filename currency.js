export const USD_TO_INR_RATE = 84;

const MONETARY_KEYWORDS = [
  "revenue",
  "sales",
  "amount",
  "price",
  "order_value",
  "profit",
  "cost",
  "income",
  "budget",
  "spend",
];

export function isMonetaryName(text = "") {
  const haystack = String(text).toLowerCase();
  return MONETARY_KEYWORDS.some((kw) => haystack.includes(kw));
}

export function isMonetaryKpi(kpi) {
  if (!kpi || kpi.kpi_type !== "numeric") return false;
  return isMonetaryName(`${kpi.key || ""} ${kpi.label || ""} ${kpi.source_column || ""}`);
}

export function convertCurrencyValue(value, currency = "USD") {
  if (typeof value !== "number" || Number.isNaN(value)) return value;
  return currency === "INR" ? value * USD_TO_INR_RATE : value;
}

export function formatCurrencyOrNumber(value, kpi = null, currency = "USD") {
  if (typeof value !== "number" || Number.isNaN(value)) {
    return String(value ?? "-");
  }

  if (kpi && !isMonetaryKpi(kpi)) {
    return value.toLocaleString(undefined, { maximumFractionDigits: 2 });
  }

  const converted = convertCurrencyValue(value, currency);
  if (currency === "INR") {
    return `₹${converted.toLocaleString("en-IN", { maximumFractionDigits: 2 })}`;
  }

  return `$${converted.toLocaleString("en-US", { maximumFractionDigits: 2 })}`;
}
