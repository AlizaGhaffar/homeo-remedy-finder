"use client";

import { useEffect, useState } from "react";
import { flushSync } from "react-dom";

type Props = {
  /** Name of the loaded repertory / materia medica, printed as the data source. */
  datasetName?: string;
};

/** Heading shown only on paper/PDF, stamped with the time of printing. */
export function PrintHeader({ datasetName }: Props) {
  const [printedAt, setPrintedAt] = useState("");

  useEffect(() => {
    const stamp = () => flushSync(() => setPrintedAt(new Date().toLocaleString()));
    window.addEventListener("beforeprint", stamp);
    return () => window.removeEventListener("beforeprint", stamp);
  }, []);

  return (
    <div className="hidden print:block">
      <h1 className="text-2xl font-bold">Repertorization report</h1>
      <p className="text-sm">Printed {printedAt}</p>
      {datasetName && <p className="text-sm">Data source: {datasetName}</p>}
    </div>
  );
}
