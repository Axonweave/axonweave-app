import { StudyRooms } from "@/features/intelligence/social/study-rooms";

export default async function RoomsPage({
  searchParams,
}: {
  searchParams: Promise<{ token?: string }>;
}) {
  const { token } = await searchParams;
  return (
    <div className="min-w-0 space-y-4">
      <div>
        <h1 className="text-foreground text-2xl font-semibold">Quiet study rooms</h1>
        <p className="text-muted-foreground mt-1 text-sm">
          Study alongside friends. You only see how many people are studying, never who, and there
          is no chat.
        </p>
      </div>
      <StudyRooms initialToken={token} />
    </div>
  );
}
