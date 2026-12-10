import { SharedMaps } from "@/features/intelligence/social/shared-maps";

export default async function SharedMapsPage({
  searchParams,
}: {
  searchParams: Promise<{ token?: string }>;
}) {
  const { token } = await searchParams;
  return (
    <div className="min-w-0 space-y-4">
      <div>
        <h1 className="text-foreground text-2xl font-semibold">Shared maps</h1>
        <p className="text-muted-foreground mt-1 text-sm">
          Share a read-only copy of a revision map, or open one a friend sent you.
        </p>
      </div>
      <SharedMaps initialToken={token} />
    </div>
  );
}
