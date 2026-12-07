export const isReportedZero = value => value === 0 || value === '0';

export function hasReportedZeroPricing(pricing) {
  if (pricing === null || typeof pricing !== 'object' || Array.isArray(pricing)) return false;
  const values = Object.values(pricing);
  return values.length > 0 && values.every(isReportedZero);
}
