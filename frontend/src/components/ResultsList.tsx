"use client";

import { Stars } from "@/components/Stars";
import { Button } from "@/components/ui/button";
import type { RemedyResult } from "@/lib/api/client";

type Props = {
  results: RemedyResult[];
  onOpenRemedy: (remedyId: number) => void;
};

/** Ranked top remedies as returned by the backend (no scoring happens here). */
export function ResultsList({ results, onOpenRemedy }: Props) {
  return (
    <ol aria-label="Top remedies" className="flex flex-col gap-2">
      {results.map((r) => (
        <li
          key={r.remedy_id}
          className="grid grid-cols-[2rem_1fr_auto] items-center gap-x-4 gap-y-2 rounded-lg border bg-background p-3 break-inside-avoid"
        >
          <span className="text-2xl font-bold text-muted-foreground">{r.rank}</span>
          <div className="min-w-0">
            <p className="text-lg font-semibold break-words">{r.name}</p>
            <p className="text-sm text-muted-foreground">
              Found in {r.covered} of {r.selected} symptoms · score {r.score} of {r.max_possible}
            </p>
          </div>
          <div className="flex flex-col items-end whitespace-nowrap">
            <Stars count={r.stars} />
            <span className="text-lg font-semibold">{r.match_percent.toFixed(1)}% match</span>
          </div>
          <Button
            variant="outline"
            onClick={() => onOpenRemedy(r.remedy_id)}
            className="col-span-2 col-start-2 h-11 justify-self-start px-4 text-base print:hidden"
          >
            Read about this remedy
          </Button>
        </li>
      ))}
    </ol>
  );
}
