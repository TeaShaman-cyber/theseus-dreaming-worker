// Missing or malformed provider accounting is not a measured zero.
export function observedTokens(value){
  return Number.isSafeInteger(value)&&value>=0?value:null;
}
