"use client";

import { useFlags } from "../shared/use-flags";
import { useInputAvailability } from "./use-input-availability";

/** Next to the document upload: adding a photo of handwritten notes. While the AI provider cannot
 *  read photos it says so; nothing is read, sent or stored. */
export function HandwrittenNotes() {
  const { isOn } = useFlags();
  const a = useInputAvailability("handwritten-notes", isOn("inputs.handwritten_notes"));
  if (!a) return null;
  return (
    <p className="text-muted-foreground text-xs">
      {a.available
        ? "Photos of handwritten notes can be read by the AI provider, but adding one is not built in yet."
        : `Adding a photo of your notes is not available. ${a.reason ?? ""}`}
    </p>
  );
}
