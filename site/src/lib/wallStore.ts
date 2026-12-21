"use client";

// Tiny shared store so other sections (the findings ladder) can point the wall at a signal.
import { useSyncExternalStore } from "react";
import type { WallMode } from "./types";

type State = { override: WallMode | null };
let state: State = { override: null };
const listeners = new Set<() => void>();

export const wallStore = {
  get: () => state,
  set(next: Partial<State>) {
    state = { ...state, ...next };
    listeners.forEach((l) => l());
  },
  subscribe(l: () => void) {
    listeners.add(l);
    return () => listeners.delete(l);
  },
};

export function useWallStore(): State {
  return useSyncExternalStore(wallStore.subscribe, wallStore.get, wallStore.get);
}

/** Point the wall at a mode and scroll to its explore stage. */
export function showOnWall(mode: WallMode) {
  wallStore.set({ override: mode });
  document.getElementById("wall-explore")?.scrollIntoView({ behavior: "smooth", block: "start" });
}
