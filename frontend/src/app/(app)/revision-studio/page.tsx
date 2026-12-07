import { StudioFolderPicker } from "@/features/revision-studio/studio-folder-picker";

export default function RevisionStudioPage() {
  return (
    <div className="min-w-0 space-y-6">
      <div>
        <h1 className="text-foreground text-2xl font-semibold">Revision Studio</h1>
        <p className="text-muted-foreground mt-1 text-sm">
          One-line notes for each topic of a folder, coloured by what you remember, with the
          knowledge graph alongside. Pick a folder to open its studio. Only you can see this.
        </p>
      </div>
      <StudioFolderPicker />
    </div>
  );
}
