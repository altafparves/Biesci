import Link from "next/link";
import { listWorkspaces } from "@/lib/api";

// Temporary Home: lists mock workspaces until the Home frames are sliced.
export default async function Home() {
  const workspaces = await listWorkspaces();
  return (
    <main className="mx-auto max-w-3xl px-8 py-16">
      <h1 className="font-serif text-4xl">Biesci</h1>
      <ul className="mt-8 space-y-3">
        {workspaces.map((w) => (
          <li key={w.id}>
            <Link href={`/w/${w.id}`} className="block rounded-2xl bg-surface p-5 shadow-sm">
              {w.name}
            </Link>
          </li>
        ))}
      </ul>
    </main>
  );
}
