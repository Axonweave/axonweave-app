"use client";

import { useEffect, useState } from "react";
import { tutorPolicyApi } from "@/lib/api/intelligence/tutor-policy";
import { useFlags } from "../shared/use-flags";

/** After the tutor asked you to try first or gave a small hint, a link that always lets you skip
 *  straight to the answer. `refreshKey` changes when a reply finishes. Never locks you out. */
export function ShowAnswerLink({
  refreshKey,
  disabled,
  onAsk,
}: {
  refreshKey: string | number;
  disabled: boolean;
  onAsk: () => void;
}) {
  const { isOn } = useFlags();
  const on = isOn("tutor_policy.try_first");
  const [show, setShow] = useState(false);

  useEffect(() => {
    if (!on) return;
    let live = true;
    tutorPolicyApi
      .tryFirst()
      .then((s) => {
        if (live) setShow(s.show_answer_link);
      })
      .catch(() => {});
    return () => {
      live = false;
    };
  }, [on, refreshKey]);

  if (!on || !show) return null;
  return (
    <div className="mx-auto mt-3 max-w-3xl">
      <button
        type="button"
        disabled={disabled}
        onClick={onAsk}
        className="text-primary text-sm underline underline-offset-2 disabled:opacity-50"
      >
        Show me the answer
      </button>
    </div>
  );
}
