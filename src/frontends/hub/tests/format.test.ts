import { expect, test } from "vitest";
import { swissDate, swissDateTime, swissDelay, swissFrancs, swissNumber, swissTime } from "../src/format";

test("formats Swiss dates and 24-hour times across the summer time change", () => {
  const winter = new Date("2026-01-31T23:30:00Z");
  expect(swissDate(winter)).toBe("01.02.2026");
  expect(swissTime(winter)).toBe("00:30");
  expect(swissTime(new Date("2026-07-01T12:05:00Z"))).toBe("14:05");
  expect(swissDateTime(new Date("2026-12-22T13:05:00Z"))).toBe("22.12.2026 14:05");
});

test("uses Swiss grouping, a decimal point and francs with two decimals", () => {
  expect(swissNumber(1250.5, 2)).toBe("1'250.50");
  expect(swissNumber(12345.6)).toBe("12'345.6");
  expect(swissFrancs(1250.5)).toBe("CHF 1'250.50");
  expect(swissFrancs(1200)).toBe("CHF 1'200.00");
});

test("signs delays in whole minutes", () => {
  expect(swissDelay(7)).toBe("+7 min");
  expect(swissDelay(0)).toBe("+0 min");
  expect(swissDelay(-2.4)).toBe("−2 min");
});
