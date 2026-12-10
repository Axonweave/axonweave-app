"use client";

import { useFlags } from "../shared/use-flags";
import { useInputAvailability } from "./use-input-availability";

/** Next to the document upload: adding a lecture recording. While the AI provider cannot listen to
 *  audio it says so; nothing is read, sent or stored. */
export function LectureAudio() {
  const { isOn } = useFlags();
  const a = useInputAvailability("lecture-audio", isOn("inputs.lecture_audio"));
  if (!a) return null;
  return (
    <p className="text-muted-foreground text-xs">
      {a.available
        ? "Recordings can be heard by the AI provider, but adding one is not built in yet."
        : `Adding a lecture recording is not available. ${a.reason ?? ""}`}
    </p>
  );
}
