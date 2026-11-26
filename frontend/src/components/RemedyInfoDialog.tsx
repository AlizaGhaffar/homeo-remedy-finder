"use client";

import { Button } from "@/components/ui/button";
import {
  Dialog,
  DialogClose,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { useKeyedRequest } from "@/hooks/useKeyedRequest";
import { getRemedy } from "@/lib/api/client";
import { renderEmphasis } from "@/lib/emphasis";

type Props = {
  remedyId: number | null;
  onClose: () => void;
};

/** Materia medica (Boericke) reference text for one remedy. */
export function RemedyInfoDialog({ remedyId, onClose }: Props) {
  const state = useKeyedRequest(remedyId === null ? null : String(remedyId), () =>
    getRemedy(remedyId as number),
  );

  return (
    <Dialog open={remedyId !== null} onOpenChange={(open) => !open && onClose()}>
      <DialogContent className="max-h-[85vh] overflow-y-auto p-6 sm:max-w-2xl">
        <DialogHeader>
          <DialogTitle className="text-2xl">
            {state.status === "success" ? state.data.name : "Remedy information"}
          </DialogTitle>
          <DialogDescription className="text-base">
            {state.status === "success"
              ? `${state.data.abbrev} · Materia Medica (Boericke)`
              : "Materia Medica (Boericke)"}
          </DialogDescription>
        </DialogHeader>
        {state.status === "loading" && <p className="text-base">Loading…</p>}
        {state.status === "error" && <p className="text-base text-destructive">{state.message}</p>}
        {state.status === "success" &&
          (state.data.sections.length === 0 ? (
            <p className="text-base">No materia medica text is loaded for this remedy.</p>
          ) : (
            state.data.sections.map((section, i) => (
              <section key={i} className="flex flex-col gap-1">
                <h3 className="text-lg font-semibold">{section.heading}</h3>
                <p className="text-base leading-relaxed whitespace-pre-line">{renderEmphasis(section.body)}</p>
              </section>
            ))
          ))}
        <DialogClose render={<Button className="h-12 justify-self-end px-6 text-base" />}>
          Close
        </DialogClose>
      </DialogContent>
    </Dialog>
  );
}
