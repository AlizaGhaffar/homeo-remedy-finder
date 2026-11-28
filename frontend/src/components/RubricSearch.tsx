"use client";

import { useState } from "react";

import { Panel, StepHeading } from "@/components/Panel";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { useDebouncedValue } from "@/hooks/useDebouncedValue";
import { useKeyedRequest } from "@/hooks/useKeyedRequest";
import { type Rubric, searchRubrics } from "@/lib/api/client";

const SEARCH_DELAY_MS = 300;
const MIN_QUERY_LENGTH = 2;

type Props = {
  selectedIds: ReadonlySet<number>;
  onAdd: (rubric: Rubric) => void;
};

/** Search box plus tappable list of matching rubrics. */
export function RubricSearch({ selectedIds, onAdd }: Props) {
  const [query, setQuery] = useState("");
  const debounced = useDebouncedValue(query.trim(), SEARCH_DELAY_MS);
  const key = debounced.length >= MIN_QUERY_LENGTH ? debounced : null;
  const state = useKeyedRequest(key, (signal) => searchRubrics(debounced, signal));

  return (
    <Panel labelledBy="search-heading">
      <StepHeading id="search-heading" step={1}>
        Find symptoms
      </StepHeading>
      <Input
        type="search"
        aria-label="Search symptoms"
        placeholder="Type a symptom, e.g. head pain morning"
        value={query}
        onChange={(e) => setQuery(e.target.value)}
        className="h-14 rounded-xl bg-background px-4 text-lg md:text-lg"
      />
      <div aria-live="polite" className="text-base text-muted-foreground">
        {state.status === "loading" && "Searching…"}
        {state.status === "error" && <span className="text-destructive">{state.message}</span>}
        {state.status === "success" && state.data.length === 0 && "No matching symptoms found."}
        {state.status === "idle" && query.trim().length < MIN_QUERY_LENGTH && "Type at least 2 letters."}
      </div>
      {state.status === "success" && state.data.length > 0 && (
        <ul aria-label="Search results" className="flex max-h-[45vh] flex-col gap-2 overflow-y-auto pr-1">
          {state.data.map((rubric) => {
            const added = selectedIds.has(rubric.id);
            return (
              <li
                key={rubric.id}
                className="flex items-center justify-between gap-3 rounded-xl border bg-background p-3 transition-colors hover:border-primary/40 hover:bg-accent/40"
              >
                <div className="min-w-0">
                  <p className="text-base font-medium break-words">{rubric.path}</p>
                  <p className="text-sm text-muted-foreground">{rubric.remedy_count} remedies</p>
                </div>
                <Button
                  onClick={() => onAdd(rubric)}
                  disabled={added}
                  aria-label={added ? `${rubric.path} already added` : `Add ${rubric.path}`}
                  className="h-12 min-w-24 px-4 text-base"
                >
                  {added ? "Added" : "Add"}
                </Button>
              </li>
            );
          })}
        </ul>
      )}
    </Panel>
  );
}
