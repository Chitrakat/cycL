import type { ComponentType } from "react";
import { BeatCircle } from "./BeatCircle";
import { DefaultCircle } from "./DefaultCircle";
import { MinimalBeatCircle } from "./MinimalBeatCircle";
import type { CircleStyleProps } from "./types";

export interface CircleStyleDefinition {
  id: string;
  label: string;
  component: ComponentType<CircleStyleProps>;
}

export const DEFAULT_CIRCLE_STYLE_ID = "minimal";

export const CIRCLE_STYLES: CircleStyleDefinition[] = [
  {
    id: DEFAULT_CIRCLE_STYLE_ID,
    label: "Minimal",
    component: DefaultCircle,
  },
  {
    id: "beat",
    label: "Beat",
    component: BeatCircle,
  },
  {
    id: "minimal-beat",
    label: "Minimal Beat",
    component: MinimalBeatCircle,
  },
];

export function circleStyleById(id: string): CircleStyleDefinition {
  return (
    CIRCLE_STYLES.find((style) => style.id === id) ??
    CIRCLE_STYLES.find((style) => style.id === DEFAULT_CIRCLE_STYLE_ID)!
  );
}
