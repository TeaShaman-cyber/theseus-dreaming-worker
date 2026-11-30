// Preserve canonical ECMAScript UTF-16 ordering independently of locale.
export function compareCodeUnits(a: string, b: string): number {
  return a < b ? -1 : a > b ? 1 : 0;
}
