const MAX_STARS = 5;

/** Star rating (1-5) as computed by the backend; readable by screen readers. */
export function Stars({ count }: { count: number }) {
  return (
    <span role="img" aria-label={`${count} out of ${MAX_STARS} stars`} className="text-xl leading-none">
      <span className="text-amber-500">{"★".repeat(count)}</span>
      <span className="text-muted-foreground/40">{"★".repeat(MAX_STARS - count)}</span>
    </span>
  );
}
