const timeZone = "Europe/Zurich";
const date = new Intl.DateTimeFormat("de-CH", {
  timeZone, day: "2-digit", month: "2-digit", year: "numeric",
});
const time = new Intl.DateTimeFormat("de-CH", {
  timeZone, hour: "2-digit", minute: "2-digit", hourCycle: "h23",
});

export const swissDate = (value: Date) => date.format(value);
export const swissTime = (value: Date) => time.format(value);
export const swissDateTime = (value: Date) => `${swissDate(value)} ${swissTime(value)}`;

export function swissNumber(value: number, decimals?: number) {
  return new Intl.NumberFormat("de-CH", {
    minimumFractionDigits: decimals,
    maximumFractionDigits: decimals,
  }).format(value).replaceAll("’", "'");
}

export const swissFrancs = (value: number) => `CHF ${swissNumber(value, 2)}`;

export function swissDelay(minutes: number) {
  const whole = Math.round(minutes);
  return `${whole < 0 ? "−" : "+"}${Math.abs(whole)} min`;
}
