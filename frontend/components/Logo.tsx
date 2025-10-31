import { cn } from "@/lib/utils";
import { SquareDashedMousePointer, Rainbow } from "lucide-react";
import Link from "next/link";
import React from "react";

function Logo({
  fontSize = "2xl",
  iconSize = 30,
}: {
  fontSize?: string;
  iconSize?: number;
}) {
  return (
    <Link
      className={cn(
        "text-2xl font-extrabold flex items-center gap-2",
        fontSize
      )}
      href="/"
    >  <div className="rounded-xl bg-gradient-to-tr from-emerald-500 to-emerald-600 p-2">
              <SquareDashedMousePointer size={iconSize} className="stroke-white" />

    </div>
      <div>
        <span className="bg-gradient-to-r from-emerald-500 to-emerald-600 bg-clip-text text-transparent">
          Arch
        </span>
        <span className="text-stone-700 dark:text-stone-300">nize</span>
      </div>
    </Link>
  );
}

export default Logo;