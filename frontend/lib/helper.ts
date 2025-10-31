import { ExecutionPhase } from "@/lib/types";
import { endOfMonth, intervalToDuration, startOfMonth } from "date-fns";
import { AppNode, Period } from "./types";

export function waitFor(ms: number) {
  return new Promise((resolve) => setTimeout(resolve, ms));
}

export function datesToDurationString(
  end: Date | string | null | undefined,
  start: Date | string | null | undefined
) {
  if (!start || !end) return null;

  const endDate = typeof end === "string" ? new Date(end) : end;
  const startDate = typeof start === "string" ? new Date(start) : start;

  if (!(endDate instanceof Date) || isNaN(endDate.getTime())) return null;
  if (!(startDate instanceof Date) || isNaN(startDate.getTime())) return null;

  const timeElapsed = endDate.getTime() - startDate.getTime();
  if (timeElapsed < 1000) {
    return `${timeElapsed} ms`;
  }

  const duration = intervalToDuration({
    start: 0,
    end: timeElapsed,
  });

  return `${duration.hours || 0}h ${duration.minutes || 0}m ${
    duration.seconds || 0
  }s`;
}

export function getAppUrl(path: string): string {
  const appUrl = process.env.NEXT_PUBLIC_APP_URL;

  return `${appUrl}/${path}`;
}

export function periodToDateRange(period: Period) {
  const startDate = startOfMonth(new Date(period.year, period.month));
  const endDate = endOfMonth(new Date(period.year, period.month));

  return { startDate, endDate };
}