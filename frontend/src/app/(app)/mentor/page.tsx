import { MentorDigest } from "@/features/intelligence/social/mentor-digest";

export default async function MentorPage({
  searchParams,
}: {
  searchParams: Promise<{ token?: string }>;
}) {
  const { token } = await searchParams;
  return (
    <div className="min-w-0 space-y-4">
      <div>
        <h1 className="text-foreground text-2xl font-semibold">Doubts for a mentor</h1>
        <p className="text-muted-foreground mt-1 text-sm">
          Share which topics you doubted this week, without sharing what you wrote.
        </p>
      </div>
      <MentorDigest initialToken={token} />
    </div>
  );
}
