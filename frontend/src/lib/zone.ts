import type { ZoneColor } from "../types";

export function zoneColorFromLevel(zone: number): ZoneColor {
  if (zone <= 2) return "deepGreen";
  if (zone <= 4) return "green";
  if (zone <= 6) return "olive";
  if (zone <= 8) return "orange";
  return "purple";
}

export function zoneColorFromProfileZone(zone: number): ZoneColor {
  if (zone <= 1) return "deepGreen";
  if (zone <= 2) return "green";
  if (zone <= 3) return "olive";
  if (zone <= 4) return "orange";
  return "purple";
}

export function themeByZoneColor(zoneColor: ZoneColor) {
  if (zoneColor === "deepGreen") {
    return {
      core: "#2EAA32",
      ring1: "rgba(46,170,50,0.45)",
      ring2: "rgba(46,170,50,0.25)",
      glowClass: "shadow-neonGreen",
    };
  }

  if (zoneColor === "green") {
    return {
      core: "#62B30F",
      ring1: "rgba(98,179,15,0.45)",
      ring2: "rgba(98,179,15,0.25)",
      glowClass: "shadow-neonGreen",
    };
  }

  if (zoneColor === "olive") {
    return {
      core: "#8DA34F",
      ring1: "rgba(141,163,79,0.45)",
      ring2: "rgba(141,163,79,0.25)",
      glowClass: "shadow-neonGreen",
    };
  }

  if (zoneColor === "orange") {
    return {
      core: "#FF9727",
      ring1: "rgba(255,151,39,0.45)",
      ring2: "rgba(255,151,39,0.25)",
      glowClass: "shadow-neonOrange",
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
