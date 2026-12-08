import Link from "next/link";
import { AccountMenu } from "@/components/AccountMenu";
import { Logo } from "@/components/Logo";
import { GlobalSearch } from "./GlobalSearch";

export function TopNavbar({ showSearch = true }: { showSearch?: boolean }) {
  return (
    <header className="flex items-center gap-6 px-8 py-5">
      <Link href="/" className="flex items-center gap-2">
        <Logo />
        <span className="font-serif text-[26px]">Biesci</span>
      </Link>

      <div className="flex flex-1 justify-center">
        {showSearch && <GlobalSearch />}
      </div>

      <AccountMenu />
    </header>
  );
}
