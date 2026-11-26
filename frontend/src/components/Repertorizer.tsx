"use client";

import { useMemo, useState } from "react";

import { Disclaimer } from "@/components/Disclaimer";
import { PrintHeader } from "@/components/PrintHeader";
import { RemedyInfoDialog } from "@/components/RemedyInfoDialog";
import { RemedyLookup } from "@/components/RemedyLookup";
import { ResultsList } from "@/components/ResultsList";
import { RubricSearch } from "@/components/RubricSearch";
import { SampleBanner } from "@/components/SampleBanner";
import { type SelectedItem, SelectedRubrics } from "@/components/SelectedRubrics";
import { Button } from "@/components/ui/button";
import { useDebouncedValue } from "@/hooks/useDebouncedValue";
import { useKeyedRequest } from "@/hooks/useKeyedRequest";
import { type Rubric, getDataset, repertorize } from "@/lib/api/client";
import type { Weight } from "@/lib/importance";

const RESULTS_DELAY_MS = 250;

/** The single main screen: search, chosen symptoms, live top remedies. */
export function Repertorizer() {
  const [selected, setSelected] = useState<SelectedItem[]>([]);
  const [openRemedyId, setOpenRemedyId] = useState<number | null>(null);

  const selectedIds = useMemo(() => new Set(selected.map((s) => s.rubric.id)), [selected]);
  const payload = useMemo(
    () => selected.map((s) => ({ rubric_id: s.rubric.id, weight: s.weight })),
    [selected],
  );
  const debouncedPayload = useDebouncedValue(payload, RESULTS_DELAY_MS);
  const resultsKey = debouncedPayload.length > 0 ? JSON.stringify(debouncedPayload) : null;
  const results = useKeyedRequest(resultsKey, () => repertorize(debouncedPayload));
  const dataset = useKeyedRequest("dataset", () => getDataset());

  const add = (rubric: Rubric) =>
    setSelected((prev) =>
      prev.some((s) => s.rubric.id === rubric.id) ? prev : [...prev, { rubric, weight: 1 }],
    );
  const changeWeight = (rubricId: number, weight: Weight) =>
    setSelected((prev) => prev.map((s) => (s.rubric.id === rubricId ? { ...s, weight } : s)));
  const remove = (rubricId: number) =>
    setSelected((prev) => prev.filter((s) => s.rubric.id !== rubricId));

  const isSample = dataset.status === "success" && dataset.data?.is_sample === true;
  const datasetName = dataset.status === "success" ? dataset.data?.name : undefined;
  const hasResults = selected.length > 0 && results.status === "success";

  return (
    <div className="flex min-h-screen flex-col">
      {isSample && <SampleBanner />}
      <header className="flex flex-wrap items-center justify-between gap-3 border-b bg-background px-4 py-3 print:hidden">
        <div className="min-w-0">
          <h1 className="text-2xl font-bold">Remedy Finder</h1>
          {datasetName && <p className="text-sm text-muted-foreground">Data source: {datasetName}</p>}
        </div>
        <Button
          variant="outline"
          onClick={() => window.print()}
          disabled={!hasResults}
          className="h-12 px-5 text-base"
        >
          Print / Save as PDF
        </Button>
      </header>

      <PrintHeader datasetName={datasetName} />

      <main className="grid flex-1 gap-6 p-4 lg:grid-cols-2 print:block">
        <div className="flex flex-col gap-6">
          <div className="print:hidden">
            <RubricSearch selectedIds={selectedIds} onAdd={add} />
          </div>
          <SelectedRubrics
            items={selected}
            onWeightChange={changeWeight}
            onRemove={remove}
            onClear={() => setSelected([])}
          />
          <div className="print:hidden">
            <RemedyLookup onOpenRemedy={setOpenRemedyId} />
          </div>
        </div>

        <section aria-labelledby="results-heading" className="flex flex-col gap-3 print:mt-6">
          <h2 id="results-heading" className="text-xl font-semibold">
            3. Top remedies
          </h2>
          <div aria-live="polite" className="text-base text-muted-foreground">
            {selected.length === 0 && "Choose one or more symptoms to see matching remedies."}
            {selected.length > 0 && results.status === "loading" && "Updating results…"}
            {selected.length > 0 && results.status === "error" && (
              <span className="text-destructive">{results.message}</span>
            )}
            {hasResults && results.data.results.length === 0 && "No remedies found for these symptoms."}
          </div>
          {hasResults && results.data.results.length > 0 && (
            <ResultsList results={results.data.results} onOpenRemedy={setOpenRemedyId} />
          )}
          <Disclaimer />
        </section>
      </main>

      <RemedyInfoDialog remedyId={openRemedyId} onClose={() => setOpenRemedyId(null)} />
    </div>
  );
}
