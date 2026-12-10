"use client";

import { useFlags } from "../shared/use-flags";
import { useInputAvailability } from "./use-input-availability";

/** In the doubt popup: a note about pasting a screenshot of a slide. While the AI provider cannot
 *  read images it says so and does nothing with a pasted image: nothing is read, sent or stored. */
export function ScreenshotDoubt() {
  const { isOn } = useFlags();
  const a = useInputAvailability("screenshot-doubt", isOn("inputs.screenshot_doubt"));
  if (!a) return null;
  if (!a.available) {
    return (
      <p className="text-muted-foreground text-xs">
        Asking about a screenshot is not available. {a.reason}
      </p>
    );
  }
  return (
    <p className="text-muted-foreground text-xs">
      Screenshots are supported by the AI provider, but attaching one is not built in yet.
    </p>
  );
}
