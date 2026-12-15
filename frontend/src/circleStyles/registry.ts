import type { ComponentType } from "react";
import { BeatCircle } from "./BeatCircle";
import { BeatTickCircle } from "./BeatTickCircle";
import { DefaultCircle } from "./DefaultCircle";
import { MinimalBeatCircle } from "./MinimalBeatCircle";
import type { CircleStyleProps } from "./types";

export interface CircleStyleDefinition {
  id: string;
  label: string;
  component: ComponentType<CircleStyleProps>;
}

export const DEFAULT_CIRCLE_STYLE_ID = "tick";

export const CIRCLE_STYLES: CircleStyleDefinition[] = [
  {
    id: DEFAULT_CIRCLE_STYLE_ID,
    label: "Concentric + Tick",
    component: DefaultCircle,
  },
  {
    id: "beat",
    label: "Minimal Beat",
    component: BeatCircle,
  },
  {
    id: "minimal-beat",
    label: "Concentric Beat + Tick",
    component: MinimalBeatCircle,
  },
  {
    id: "beat-tick",
    label: "Minimal Beat + Tick",
    component: BeatTickCircle,
  },
];

export function circleStyleById(id: string): CircleStyleDefinition {
  return (
    CIRCLE_STYLES.find((style) => style.id === id) ??
    CIRCLE_STYLES.find((style) => style.id === DEFAULT_CIRCLE_STYLE_ID)!
  );
}
