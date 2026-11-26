"use client";

import { Button } from "@/components/ui/button";
import type { Rubric } from "@/lib/api/client";
import { IMPORTANCE_LEVELS, type Weight, importanceLabel } from "@/lib/importance";

export type SelectedItem = { rubric: Rubric; weight: Weight };

type Props = {
  items: SelectedItem[];
  onWeightChange: (rubricId: number, weight: Weight) => void;
  onRemove: (rubricId: number) => void;
  onClear: () => void;
};

/** The doctor's chosen rubrics with an importance control for each. */
export function SelectedRubrics({ items, onWeightChange, onRemove, onClear }: Props) {
  return (
    <section aria-labelledby="selected-heading" className="flex flex-col gap-3">
      <div className="flex items-center justify-between gap-2">
        <h2 id="selected-heading" className="text-xl font-semibold">
          2. Chosen symptoms ({items.length})
        </h2>
        {items.length > 0 && (
          <Button variant="outline" onClick={onClear} className="h-11 px-4 text-base print:hidden">
            Clear all
          </Button>
        )}
      </div>
      {items.length === 0 ? (
        <p className="text-base text-muted-foreground">
          No symptoms chosen yet. Search above and tap &ldquo;Add&rdquo;.
        </p>
      ) : (
        <ul aria-label="Chosen symptoms" className="flex flex-col gap-2">
          {items.map(({ rubric, weight }) => (
            <li key={rubric.id} className="flex flex-col gap-3 rounded-lg border bg-background p-3">
              <div className="flex items-start justify-between gap-3">
                <p className="text-base font-medium break-words">{rubric.path}</p>
                <Button
                  variant="destructive"
                  onClick={() => onRemove(rubric.id)}
                  aria-label={`Remove ${rubric.path}`}
                  className="h-11 px-4 text-base print:hidden"
                >
                  Remove
                </Button>
              </div>
              <div
                role="group"
                aria-label={`How important is ${rubric.path}?`}
                className="flex flex-wrap items-center gap-2 print:hidden"
              >
                <span className="text-sm text-muted-foreground">How important?</span>
                {IMPORTANCE_LEVELS.map((level) => (
                  <Button
                    key={level.weight}
                    variant={level.weight === weight ? "default" : "outline"}
                    aria-pressed={level.weight === weight}
                    onClick={() => onWeightChange(rubric.id, level.weight)}
                    className="h-11 px-4 text-base"
                  >
                    {level.label}
                  </Button>
                ))}
              </div>
              <p className="hidden text-sm print:block">Importance: {importanceLabel(weight)}</p>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
