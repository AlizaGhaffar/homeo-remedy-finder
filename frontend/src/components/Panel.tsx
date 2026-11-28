import type { ReactNode } from "react";

import { cn } from "cn";

type PanelProps = {
  /** id of the heading that names this section. */
  labelledBy: string;
  className?: string;
  children: ReactNode;
};

/** White rounded card that holds one part of the main screen. */
export function Panel({ labelledBy, className, children }: PanelProps) {
  return (
    <section
      aria-labelledby={labelledBy}
      className={cn(
        "flex flex-col gap-3 rounded-2xl border bg-card p-4 shadow-sm sm:p-5",
        "print:rounded-none print:border-0 print:p-0 print:shadow-none",
        className,
      )}
    >
      {children}
    </section>
  );
}

type StepHeadingProps = {
  id: string;
  /** Step number shown in the round badge; omitted for extra sections. */
  step?: number;
  children: ReactNode;
};

/** Section heading with a round teal step number, read as "1. Title". */
export function StepHeading({ id, step, children }: StepHeadingProps) {
  return (
    <h2 id={id} className="flex items-center gap-3 font-heading text-xl font-semibold">
      {step !== undefined && (
        <>
          <span
            aria-hidden="true"
            className="flex size-9 shrink-0 items-center justify-center rounded-full bg-primary font-sans text-base font-bold text-primary-foreground print:hidden"
          >
            {step}
          </span>
          <span className="sr-only print:not-sr-only">{step}. </span>
        </>
      )}
      <span>{children}</span>
    </h2>
  );
}
