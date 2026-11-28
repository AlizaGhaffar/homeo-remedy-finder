import type { RemedyResult, Rubric, RubricSearch } from "@/lib/api/client";

export const headPain: Rubric = { id: 1, chapter: "HEAD", path: "HEAD > Pain", remedy_count: 5 };
export const headPainMorning: Rubric = {
  id: 2,
  chapter: "HEAD",
  path: "HEAD > Pain > morning",
  remedy_count: 3,
};

/** A search answer with one symptom part holding the given rubrics. */
export function searchAnswer(rubrics: Rubric[], overrides: Partial<RubricSearch["parts"][number]> = {}): RubricSearch {
  return {
    parts: [
      { text: "head pain", words: ["head", "pain"], unknown_words: [], all_words_matched: true, rubrics, ...overrides },
    ],
  };
}

export function result(overrides: Partial<RemedyResult> = {}): RemedyResult {
  return {
    rank: 1,
    remedy_id: 10,
    name: "SAMPLE Remedy Alpha",
    score: 8,
    max_possible: 9,
    match_percent: 88.9,
    covered: 2,
    selected: 2,
    coverage: 1,
    stars: 5,
    ...overrides,
  };
}
