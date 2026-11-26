/** Medical disclaimer shown on every results page and on the printout. */
export function Disclaimer() {
  return (
    <aside
      aria-label="Medical disclaimer"
      className="rounded-lg border bg-background p-4 text-sm text-muted-foreground"
    >
      <strong className="text-foreground">Medical disclaimer:</strong> This tool only ranks
      remedies from the repertory rubrics you select. It does not diagnose or prescribe. The
      final choice of remedy, potency and dose is the doctor&apos;s professional decision.
    </aside>
  );
}
