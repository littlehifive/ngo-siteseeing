const BASE = process.env.NEXT_PUBLIC_BASE_PATH ?? "";

/** Prefix a path under /public with the deploy base path. */
export function asset(path: string): string {
  return `${BASE}/${path.replace(/^\//, "")}`;
}
