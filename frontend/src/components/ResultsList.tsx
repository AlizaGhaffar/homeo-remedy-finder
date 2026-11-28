"use client";

import { Stars } from "@/components/Stars";
import { Button } from "@/components/ui/button";
import type { RemedyResult } from "@/lib/api/client";
import { cn } from "cn";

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
          className={cn(
            "grid grid-cols-[2.5rem_1fr_auto] items-center gap-x-4 gap-y-2 rounded-xl border bg-background p-3 break-inside-avoid sm:p-4",
            r.rank === 1 && "border-primary/50 bg-accent/50 shadow-sm ring-1 ring-primary/20",
            "print:bg-white print:shadow-none print:ring-0",
          )}
        >
          <span
            className={cn(
              "flex size-10 items-center justify-center rounded-full text-lg font-bold",
              r.rank === 1 ? "bg-primary text-primary-foreground" : "bg-muted text-muted-foreground",
              "print:bg-white print:text-black",
            )}
          >
            {r.rank}
          </span>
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
          <div
            aria-hidden="true"
            className="col-span-2 col-start-2 h-2 overflow-hidden rounded-full bg-muted print:hidden"
          >
            <div className="h-full rounded-full bg-primary" style={{ width: `${r.match_percent}%` }} />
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
