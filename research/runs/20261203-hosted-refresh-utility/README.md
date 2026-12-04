# Hosted refresh transport calibration (#190)

22 request identities frozen before execution at
5fafac7f4ca65f6e3f00805283287ac45db59434. Two pilot requests, on
cost-new-evidence, both used the frozen v2 message content without CPU
grammar and without reduced reasoning budget. Remaining 20 unstarted.

- Super, source 5fafac7: 69.748s, 663 input / 8267 completion /
  8093 reasoning tokens, HTTP200, stop and DONE, 747311 captured bytes.
  Original strict projection rejected a different reported backend ID:
  requested nvidia/nemotron-3.5-super-vl-120b-a12b versus served label
  private/nvidia/nemotron-3.5-super-120b-a12b. No alias/checkpoint proof.
- Solar, source ae291a3: Python catalog HTML403, native curl catalog200.
  No POST in the failed preflight. Existing supported curl client then
  returned HTTP200, 1.274s, 678 input / 90 completion / 0 reported
  reasoning, stop and final usage, clean curl exit0, no DONE.
  Original strict projection recorded INCOMPLETE_STREAM.
  Related public evidence: https://github.com/NousResearch/hermes-agent/issues/90848
  documents the missing sentinel for Solar/LongCat and Hermes's repair.
  New narrow Nous EOF rule requires complete framing, no later content
  or error after stop, final valid usage and successful native transfer.
  No fabricated sentinel. This is a research policy, not provider-wide
  compatibility qualification.

Both originals independently re-read against exact private raw hashes.
The versioned derived projection recognizes complete transport on both
without altering original receipts or dispatching new requests. The
new rule is tested on local fixtures; no second live call claimed.
Final public text and hashes preserved in pilot.json; raw reasoning,
headers and stream bytes remain in owner-private VM custody, not Git.
Loss of that VM would prevent raw-wire replay; public aggregate is not
a backup of the full capture.

Neither pilot satisfies the frozen strict output/content rubric.
Super supplies measured reuse and latency uncertainty but invalid I
suffix instead of PI; identity remains differently reported. Solar
uses RETAIN instead of UPDATE and invalid P|I suffix. A completed
transport is not an accepted knowledge proposal. No model ranking,
production admission, full downstream utility or monetary saving claim.

Transport: native output ceilings 131072, Super high reasoning; Solar
current zero-price catalog guard. NIM uses donor phase deadlines
120/3600/3720 and 32 MiB capture; curl uses native connect/total clocks
plus 50 ms phase polling and the same capture bound. Bounds remain
explicit, not unlimited; a limit-triggered attempt is incomplete, not
a semantic failure. No paid route, automatic retries or new credentials.
Solar reports cost=0; NIM actual billing is unknown.

## Subsequent complete series

See [complete comparison](complete/README.md) for all 22 attempts and frozen
routing replay. The pilot counts above describe the original checkpoint.
