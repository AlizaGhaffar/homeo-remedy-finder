/** Plain-language labels for rubric weight (backend accepts 1-3). */
export const IMPORTANCE_LEVELS = [
  { weight: 1, label: "Normal" },
  { weight: 2, label: "Important" },
  { weight: 3, label: "Very important" },
] as const;

export type Weight = (typeof IMPORTANCE_LEVELS)[number]["weight"];

export function importanceLabel(weight: number): string {
  return IMPORTANCE_LEVELS.find((l) => l.weight === weight)?.label ?? String(weight);
}
