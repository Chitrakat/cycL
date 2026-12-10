import type { ComponentType } from "react";
import { DefaultCircle } from "./DefaultCircle";
import type { CircleStyleProps } from "./types";

export interface CircleStyleDefinition {
  id: string;
  label: string;
  component: ComponentType<CircleStyleProps>;
}

export const DEFAULT_CIRCLE_STYLE_ID = "default";

export const CIRCLE_STYLES: CircleStyleDefinition[] = [
  {
    id: DEFAULT_CIRCLE_STYLE_ID,
    label: "Default",
    component: DefaultCircle,
  },
];

export function circleStyleById(id: string): CircleStyleDefinition {
  return (
    CIRCLE_STYLES.find((style) => style.id === id) ??
    CIRCLE_STYLES.find((style) => style.id === DEFAULT_CIRCLE_STYLE_ID)!
  );
}
