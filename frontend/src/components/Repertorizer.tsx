"use client";

import { Leaf, Printer } from "lucide-react";
import { useMemo, useState } from "react";

import { Disclaimer } from "@/components/Disclaimer";
import { Panel, StepHeading } from "@/components/Panel";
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
      <header className="border-b bg-card/80 backdrop-blur print:hidden">
        <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-3 px-4 py-4 sm:px-6">
          <div className="flex min-w-0 flex-1 basis-80 items-center gap-3">
            <span
              aria-hidden="true"
              className="flex size-12 shrink-0 items-center justify-center rounded-2xl bg-primary text-primary-foreground shadow-sm"
            >
              <Leaf className="size-6" />
            </span>
            <div className="min-w-0">
              <h1 className="font-heading text-3xl font-semibold tracking-tight text-primary">
                Remedy Finder
              </h1>
              {datasetName && (
                <p className="max-w-3xl text-sm text-muted-foreground">Data source: {datasetName}</p>
              )}
            </div>
          </div>
          <Button
            variant="outline"
            onClick={() => window.print()}
            disabled={!hasResults}
            className="h-12 gap-2 rounded-xl px-5 text-base"
          >
            <Printer aria-hidden="true" className="size-5" />
            Print / Save as PDF
          </Button>
        </div>
      </header>

      <PrintHeader datasetName={datasetName} />

      <main className="mx-auto grid w-full max-w-7xl flex-1 items-start gap-6 p-4 sm:p-6 lg:grid-cols-2 print:block print:p-0">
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

        <Panel labelledBy="results-heading" className="print:mt-6">
          <StepHeading id="results-heading" step={3}>
            Top remedies
          </StepHeading>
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
        </Panel>
      </main>

      <RemedyInfoDialog remedyId={openRemedyId} onClose={() => setOpenRemedyId(null)} />
    </div>
  );
}
