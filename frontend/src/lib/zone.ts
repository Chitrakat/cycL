import type { ZoneColor } from "../types";

export function zoneColorFromLevel(zone: number): ZoneColor {
  if (zone <= 3) return "green";
  if (zone <= 5) return "orange";
  if (zone <= 8) return "red";
  return "purple";
}

export function zoneColorFromProfileZone(zone: number): ZoneColor {
  return zoneColorFromLevel(zone);
}

export function themeByZoneColor(zoneColor: ZoneColor) {
  if (zoneColor === "green") {
    return {
      core: "#5EAA12",
      ring1: "rgba(94,170,18,0.45)",
      ring2: "rgba(94,170,18,0.25)",
      glowClass: "shadow-neonGreen",
    };
  }

  if (zoneColor === "orange") {
    return {
      core: "#FF8D28",
      ring1: "rgba(255,141,40,0.45)",
      ring2: "rgba(255,141,40,0.25)",
      glowClass: "shadow-neonOrange",
    };
  }

  if (zoneColor === "red") {
    return {
      core: "#FF383C",
      ring1: "rgba(255,56,60,0.45)",
      ring2: "rgba(255,56,60,0.25)",
      glowClass: "shadow-neonRed",
    };
  }

  return {
    core: "#CF00B4",
    ring1: "rgba(207,0,180,0.45)",
    ring2: "rgba(207,0,180,0.25)",
    glowClass: "",
  };
}

export function parseZoneFromPower(value: number): number {
  const scaled = Math.round(value * 10);
  if (scaled < 1) return 1;
  if (scaled > 10) return 10;
  return scaled;
}
