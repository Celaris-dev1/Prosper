// Launch numbers. Keep null until the real value is measured.
// builds: distinct builds on record (training exports + the swarm workers + the dev workspace), counted 2026-10-14. Re-count right before posting.
// While a value is null the video shows "—" with a PLACEHOLDER tag.
export const stats: {
  builds: number;
  passed: number | null;
  medianMinutes: number | null;
} = {
  builds: 179,
  passed: null,
  medianMinutes: null,
};
