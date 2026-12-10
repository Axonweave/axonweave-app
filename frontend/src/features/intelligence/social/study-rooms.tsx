"use client";

import { useCallback, useEffect, useState } from "react";
import { Button } from "@/components/ui/button";
import { roomsApi, type StudyRoom } from "@/lib/api/intelligence/social";
import { useFlags } from "../shared/use-flags";

const BEAT_MS = 60_000;

function Room({
  room,
  onChange,
}: {
  room: StudyRoom;
  onChange: (rooms: StudyRoom[] | null) => void;
}) {
  const [studying, setStudying] = useState(false);
  const [count, setCount] = useState(room.studying_now);

  useEffect(() => {
    if (!studying) return;
    let live = true;
    const beat = () =>
      roomsApi
        .heartbeat(room.id)
        .then((r) => {
          if (live) setCount(r.studying_now);
        })
        .catch(() => {});
    void beat();
    const t = setInterval(beat, BEAT_MS);
    return () => {
      live = false;
      clearInterval(t);
    };
  }, [studying, room.id]);

  return (
    <li className="space-y-2 rounded-lg border p-3 text-sm">
      <div className="font-medium">{room.name}</div>
      <p className="text-muted-foreground">
        {count} studying now · {room.members} in the room. Nobody is named and there is no chat.
      </p>
      <div className="flex flex-wrap gap-2">
        <Button
          size="sm"
          variant={studying ? "default" : "outline"}
          onClick={() => setStudying((s) => !s)}
        >
          {studying ? "I have stopped" : "I am studying now"}
        </Button>
        <Button
          size="sm"
          variant="outline"
          onClick={() =>
            void (room.role === "owner" ? roomsApi.revoke(room.id) : roomsApi.leave(room.id))
              .then(onChange)
              .catch(() => onChange(null))
          }
        >
          {room.role === "owner" ? "End room and revoke link" : "Leave"}
        </Button>
      </div>
    </li>
  );
}

/** Quiet study rooms: share an invite link, see how many people are studying, nothing else. */
export function StudyRooms({ initialToken }: { initialToken?: string }) {
  const { isOn } = useFlags();
  const on = isOn("social.rooms");
  const [rooms, setRooms] = useState<StudyRoom[] | null>(null);
  const [name, setName] = useState("");
  const [token, setToken] = useState(initialToken ?? "");
  const [invite, setInvite] = useState<string | null>(null);
  const [error, setError] = useState(false);

  const load = useCallback(() => {
    roomsApi
      .list()
      .then(setRooms)
      .catch(() => setError(true));
  }, []);

  useEffect(() => {
    if (on) load();
  }, [on, load]);

  if (!on) return <p className="text-muted-foreground text-sm">Study rooms are not switched on.</p>;

  async function create(e: React.FormEvent) {
    e.preventDefault();
    setError(false);
    try {
      const r = await roomsApi.create(name.trim());
      setInvite(
        `${window.location.origin}/rooms?token=${encodeURIComponent(r.invite_token ?? "")}`,
      );
      setName("");
      load();
    } catch {
      setError(true);
    }
  }

  async function join(e: React.FormEvent) {
    e.preventDefault();
    setError(false);
    try {
      await roomsApi.join(token.trim());
      setToken("");
      load();
    } catch {
      setError(true);
    }
  }

  return (
    <div className="space-y-4">
      {error ? <p className="text-destructive text-sm">That did not work.</p> : null}
      {invite ? (
        <div className="space-y-1 rounded-lg border p-3 text-sm">
          <p className="font-medium">Your invite link (shown only now)</p>
          <code className="block text-xs break-all">{invite}</code>
          <p className="text-muted-foreground text-xs">
            Anyone with this link can join until you end the room.
          </p>
        </div>
      ) : null}
      <ul className="space-y-2">
        {(rooms ?? []).map((r) => (
          <Room key={r.id} room={r} onChange={(next) => (next ? setRooms(next) : load())} />
        ))}
      </ul>
      {rooms && rooms.length === 0 ? (
        <p className="text-muted-foreground text-sm">You are not in a room yet.</p>
      ) : null}
      <form onSubmit={(e) => void create(e)} className="flex flex-wrap items-end gap-2 text-sm">
        <label className="flex flex-col gap-1">
          Room name
          <input
            className="border-input bg-background rounded-md border px-2 py-1"
            value={name}
            maxLength={60}
            onChange={(e) => setName(e.target.value)}
          />
        </label>
        <Button size="sm" type="submit">
          Make a room
        </Button>
      </form>
      <form onSubmit={(e) => void join(e)} className="flex flex-wrap items-end gap-2 text-sm">
        <label className="flex flex-col gap-1">
          Invite code from a friend
          <input
            className="border-input bg-background rounded-md border px-2 py-1"
            value={token}
            onChange={(e) => setToken(e.target.value)}
          />
        </label>
        <Button size="sm" type="submit" disabled={token.trim().length < 10}>
          Join
        </Button>
      </form>
    </div>
  );
}
