"use client";

import { useState } from "react";

import { Panel, StepHeading } from "@/components/Panel";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { useDebouncedValue } from "@/hooks/useDebouncedValue";
import { useKeyedRequest } from "@/hooks/useKeyedRequest";
import { searchRemedies } from "@/lib/api/client";

const SEARCH_DELAY_MS = 300;
const MIN_QUERY_LENGTH = 2;

type Props = {
  onOpenRemedy: (remedyId: number) => void;
};

/** Find a remedy by name or abbreviation and open its materia medica text directly. */
export function RemedyLookup({ onOpenRemedy }: Props) {
  const [query, setQuery] = useState("");
  const debounced = useDebouncedValue(query.trim(), SEARCH_DELAY_MS);
  const key = debounced.length >= MIN_QUERY_LENGTH ? debounced : null;
  const state = useKeyedRequest(key, (signal) => searchRemedies(debounced, signal));

  return (
    <Panel labelledBy="lookup-heading" className="bg-secondary/50">
      <StepHeading id="lookup-heading">Look up a remedy</StepHeading>
      <p className="text-base text-muted-foreground">
        Read the Materia Medica (Boericke) text of any remedy, without choosing symptoms.
      </p>
      <Input
        type="search"
        aria-label="Search remedies"
        placeholder="Type a remedy name, e.g. Belladonna or Bell."
        value={query}
        onChange={(e) => setQuery(e.target.value)}
        className="h-14 rounded-xl bg-background px-4 text-lg md:text-lg"
      />
      <div aria-live="polite" className="text-base text-muted-foreground">
        {state.status === "loading" && "Searching…"}
        {state.status === "error" && <span className="text-destructive">{state.message}</span>}
        {state.status === "success" && state.data.length === 0 && "No matching remedies found."}
      </div>
      {state.status === "success" && state.data.length > 0 && (
        <ul aria-label="Remedy search results" className="flex max-h-[45vh] flex-col gap-2 overflow-y-auto pr-1">
          {state.data.map((remedy) => (
            <li key={remedy.id}>
              <Button
                variant="outline"
                onClick={() => onOpenRemedy(remedy.id)}
                aria-label={`Read about ${remedy.name}`}
                className="h-auto min-h-12 w-full justify-start gap-3 rounded-xl bg-background px-4 hover:border-primary/40 hover:bg-accent/40 py-2 text-left text-base whitespace-normal"
              >
                <span className="font-medium">{remedy.name}</span>
                <span className="text-muted-foreground">{remedy.abbrev}</span>
              </Button>
            </li>
          ))}
        </ul>
      )}
    </Panel>
  );
}
