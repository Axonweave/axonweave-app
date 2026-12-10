import { FriendChallenges } from "@/features/intelligence/social/friend-challenges";

export default async function ChallengesPage({
  searchParams,
}: {
  searchParams: Promise<{ token?: string }>;
}) {
  const { token } = await searchParams;
  return (
    <div className="min-w-0 space-y-4">
      <div>
        <h1 className="text-foreground text-2xl font-semibold">Friend challenges</h1>
        <p className="text-muted-foreground mt-1 text-sm">
          Test a friend with three questions, or answer one they sent you.
        </p>
      </div>
      <FriendChallenges initialToken={token} />
    </div>
  );
}
