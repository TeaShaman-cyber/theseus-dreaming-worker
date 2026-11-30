// Preserve the ECMAScript default string sort order, including surrogate pairs.
// Canonical IDs and receipt hashes must not depend on locale or ICU settings.
export function compareCodeUnits(a,b) {
  return a<b?-1:a>b?1:0;
}
