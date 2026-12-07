"use client";

import Link from "next/link";
import { useState } from "react";
import { EmptyState } from "@/components/ui/empty-state";
import { ErrorDisplay } from "@/components/ui/error-display";
import { LoadingSpinner } from "@/components/ui/loading";
import { useAsync } from "@/hooks/use-async";
import { workspacesApi } from "@/lib/api/workspaces";
import { useRooms } from "@/features/workspaces/current-workspace";
import { environmentHref, makeContext } from "@/lib/learning-context";

const SELECT_CLASS = "border-border bg-background h-9 rounded-lg border px-2 text-sm";

/** The studio is built per folder, so the sidebar entry starts by choosing one. */
export function StudioFolderPicker() {
  const workspaces = useAsync(() => workspacesApi.list(false).then((r) => r.data), []);
  const [picked, setPicked] = useState<string | null>(null);
  const list = workspaces.data ?? [];
  const workspaceId =
    (picked && list.find((w) => w.id === picked)?.id) ??
    list.find((w) => w.is_default)?.id ??
    list[0]?.id ??
    null;
  const rooms = useRooms(workspaceId);

  if (workspaces.error) {
    return (
      <ErrorDisplay
        title="Could not load"
        message="Could not load your workspaces."
        onRetry={workspaces.reload}
      />
    );
  }
  if (workspaces.loading || !workspaceId) {
    return workspaces.loading ? (
      <div className="flex min-h-[160px] items-center justify-center" aria-busy="true">
        <LoadingSpinner />
      </div>
    ) : (
      <EmptyState title="No workspaces yet" description="Create a workspace and a folder first." />
    );
  }

  const folders = rooms.data ?? [];
  return (
    <div className="space-y-4">
      <p className="text-muted-foreground text-sm">
        Looking for flashcards due today?{" "}
        <Link href="/revision" className="text-primary underline underline-offset-2">
          Open flashcard reviews
        </Link>
      </p>
      {list.length > 1 ? (
        <label className="flex items-center gap-2 text-sm">
          Workspace
          <select
            className={SELECT_CLASS}
            value={workspaceId}
            onChange={(e) => setPicked(e.target.value)}
          >
            {list.map((w) => (
              <option key={w.id} value={w.id}>
                {w.name}
              </option>
            ))}
          </select>
        </label>
      ) : null}
      {rooms.loading ? (
        <div className="flex min-h-[120px] items-center justify-center" aria-busy="true">
          <LoadingSpinner />
        </div>
      ) : folders.length === 0 ? (
        <EmptyState
          title="No folders yet"
          description="Create a folder and add materials, then build its knowledge graph."
        />
      ) : (
        <ul className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
          {folders.map((f) => (
            <li key={f.id}>
              <Link
                href={environmentHref(makeContext({ workspaceId, subjectId: f.id }), "studio")}
                className="border-border bg-card hover:border-foreground/30 focus-visible:ring-ring block rounded-xl border p-4 transition-colors focus-visible:ring-2 focus-visible:outline-none"
              >
                <span className="text-foreground block text-sm font-semibold">{f.name}</span>
                <span className="text-muted-foreground text-xs">Open Revision Studio</span>
              </Link>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
