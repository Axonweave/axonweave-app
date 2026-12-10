"use client";

import { useEffect, useState } from "react";
import { subjectsApi } from "@/lib/api/subjects";
import { workspacesApi } from "@/lib/api/workspaces";

export interface SubjectChoice {
  id: string;
  name: string;
}

/** The learner's own subjects across their workspaces, for a picker. Empty while off or loading. */
export function useSubjectChoices(on: boolean): SubjectChoice[] {
  const [subjects, setSubjects] = useState<SubjectChoice[]>([]);
  useEffect(() => {
    if (!on) return;
    let live = true;
    (async () => {
      try {
        const ws = (await workspacesApi.list()).data;
        const all: SubjectChoice[] = [];
        for (const w of ws) {
          const page = await subjectsApi.list(w.id, { limit: 100 });
          all.push(...page.data.map((s) => ({ id: s.id, name: s.name })));
        }
        if (live) setSubjects(all);
      } catch {
        // the picker stays empty
      }
    })();
    return () => {
      live = false;
    };
  }, [on]);
  return subjects;
}
