export function signalColors(green: boolean): { red: number[]; green: number[] } {
  return {
    red: green ? [0.16, 0.025, 0.035, 1] : [1, 0.08, 0.12, 1],
    green: green ? [0.1, 1, 0.48, 1] : [0.015, 0.13, 0.06, 1],
  };
}
