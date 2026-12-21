// Three columns of real first screens drifting at different speeds: the breadth of the sample,
// before any analysis. Static under reduced motion.

import { asset } from "@/lib/asset";
import type { Tile } from "@/lib/types";

export default function HeroMosaic({ tiles }: { tiles: Tile[] }) {
  const cols = [0, 1, 2].map((c) => tiles.filter((_, i) => i % 3 === c));
  const speeds = ["70s", "95s", "80s"];
  return (
    <div className="relative h-full w-full overflow-hidden [mask-image:linear-gradient(to_bottom,transparent,black_12%,black_88%,transparent)]" aria-hidden>
      <div className="grid h-full grid-cols-3 gap-2 [transform:perspective(1400px)_rotateX(18deg)_rotateZ(-8deg)_scale(1.25)]">
        {cols.map((col, c) => (
          <div key={c} className={c === 1 ? "-mt-24" : ""}>
            <div className="drift flex flex-col gap-2" style={{ ["--drift-duration" as string]: speeds[c] }}>
              {[...col, ...col].map((t, i) => (
                // eslint-disable-next-line @next/next/no-img-element
                <img
                  key={`${t.id}-${i}`}
                  src={asset(t.thumb)}
                  alt=""
                  width={480}
                  height={300}
                  loading={i < 3 ? "eager" : "lazy"}
                  decoding="async"
                  className="block aspect-[16/10] w-full object-cover"
                  style={{ background: t.color }}
                />
              ))}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
