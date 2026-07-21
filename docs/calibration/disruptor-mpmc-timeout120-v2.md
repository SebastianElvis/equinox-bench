# Disruptor MPMC authoritative 120-second result

The exact upstream two-reader Disruptor profile was rerun only after all other
semantic-probe containers exited. Process checks recorded zero semantic
containers before the run, exactly one during the run, and zero after it.

Both directions remained SANY-clean timeouts at 120 seconds. At the one-minute
progress point they had already generated more than 7.05 million states and
found more than 1.73 million distinct states, with roughly 5,000 states still
queued. This serialized result is authoritative: the profile is not eligible
for semantic-gold promotion under the 120-second ceiling.

The earlier contended retry remains separately frozen and explicitly excluded
from classification.
