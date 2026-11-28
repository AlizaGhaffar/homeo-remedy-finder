"use client";

import { useState } from "react";

import { Panel, StepHeading } from "@/components/Panel";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { useDebouncedValue } from "@/hooks/useDebouncedValue";
import { useKeyedRequest } from "@/hooks/useKeyedRequest";
import { type Rubric, type SymptomPart, searchRubrics } from "@/lib/api/client";

const SEARCH_DELAY_MS = 400;
const MIN_QUERY_LENGTH = 2;
/** With several symptoms, each first shows this many rubrics so all symptoms stay in view. */
const PREVIEW_COUNT = 5;

type Props = {
  selectedIds: ReadonlySet<number>;
  onAdd: (rubric: Rubric) => void;
};

/** Search box (keywords or a whole sentence) plus tappable rubrics for each symptom. */
export function RubricSearch({ selectedIds, onAdd }: Props) {
  const [query, setQuery] = useState("");
  const debounced = useDebouncedValue(query.trim(), SEARCH_DELAY_MS);
  const key = debounced.length >= MIN_QUERY_LENGTH ? debounced : null;
  const state = useKeyedRequest(key, (signal) => searchRubrics(debounced, signal));
  const parts = state.status === "success" ? state.data.parts : [];
  const found = parts.some((p) => p.rubrics.length > 0);

  return (
    <Panel labelledBy="search-heading">
      <StepHeading id="search-heading" step={1}>
        Find symptoms
      </StepHeading>
      <p className="text-base text-muted-foreground">
        Type a symptom or a whole sentence, in English or Roman Urdu. Separate symptoms with
        &ldquo;and&rdquo;, &ldquo;aur&rdquo; or a comma.
      </p>
      <Input
        type="search"
        aria-label="Search symptoms"
        placeholder="e.g. raat ko ghabrahat aur pyaas bohat"
        value={query}
        onChange={(e) => setQuery(e.target.value)}
        className="h-14 rounded-xl bg-background px-4 text-lg md:text-lg"
      />
      <div aria-live="polite" className="text-base text-muted-foreground">
        {state.status === "loading" && "Searching…"}
        {state.status === "error" && <span className="text-destructive">{state.message}</span>}
        {state.status === "success" && !found && "No matching symptoms found."}
        {state.status === "idle" && query.trim().length < MIN_QUERY_LENGTH && "Type at least 2 letters."}
      </div>
      {parts.length > 0 && (
        <div className="flex max-h-[55vh] flex-col gap-4 overflow-y-auto pr-1">
          {parts.map((part, i) => (
            <PartResults
              key={`${i}-${part.text}`}
              part={part}
              showTitle={parts.length > 1}
              selectedIds={selectedIds}
              onAdd={onAdd}
            />
          ))}
        </div>
      )}
    </Panel>
  );
}

type PartProps = {
  part: SymptomPart;
  showTitle: boolean;
  selectedIds: ReadonlySet<number>;
  onAdd: (rubric: Rubric) => void;
};

/** What was searched for one symptom of the sentence, and the rubrics found. */
function PartResults({ part, showTitle, selectedIds, onAdd }: PartProps) {
  const [showAll, setShowAll] = useState(!showTitle);
  const shown = showAll ? part.rubrics : part.rubrics.slice(0, PREVIEW_COUNT);
  return (
    <div className="flex flex-col gap-2">
      {showTitle && <p className="font-heading text-lg font-semibold">&ldquo;{part.text}&rdquo;</p>}
      {part.words.length > part.unknown_words.length && (
        <p className="text-sm text-muted-foreground">
          Searching for:{" "}
          <span className="font-medium text-foreground">
            {part.words.filter((w) => !part.unknown_words.includes(w)).join(", ")}
          </span>
        </p>
      )}
      {part.unknown_words.length > 0 && (
        <p className="rounded-lg bg-star/10 px-3 py-2 text-sm">
          Not found in the repertory, left out: <strong>{part.unknown_words.join(", ")}</strong>
        </p>
      )}
      {part.rubrics.length > 0 && !part.all_words_matched && (
        <p className="text-sm text-muted-foreground">
          No symptom has all these words. Closest matches:
        </p>
      )}
      {part.rubrics.length > 0 && (
        <ul
          aria-label={showTitle ? `Search results for ${part.text}` : "Search results"}
          className="flex flex-col gap-2"
        >
          {shown.map((rubric) => (
            <RubricRow
              key={rubric.id}
              rubric={rubric}
              added={selectedIds.has(rubric.id)}
              onAdd={onAdd}
            />
          ))}
        </ul>
      )}
      {shown.length < part.rubrics.length && (
        <Button
          variant="outline"
          onClick={() => setShowAll(true)}
          className="h-11 self-start rounded-xl px-4 text-base"
        >
          Show all {part.rubrics.length} for &ldquo;{part.text}&rdquo;
        </Button>
      )}
    </div>
  );
}

type RowProps = { rubric: Rubric; added: boolean; onAdd: (rubric: Rubric) => void };

function RubricRow({ rubric, added, onAdd }: RowProps) {
  return (
    <li className="flex items-center justify-between gap-3 rounded-xl border bg-background p-3 transition-colors hover:border-primary/40 hover:bg-accent/40">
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
}
