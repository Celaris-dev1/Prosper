// Launch numbers. Keep null until the real value is measured.
// While a value is null the video shows "—" with a PLACEHOLDER tag.
export const stats: {
  builds: number;
  passed: number | null;
  medianMinutes: number | null;
} = {
  builds: 50,
  passed: null,
  medianMinutes: null,
};
