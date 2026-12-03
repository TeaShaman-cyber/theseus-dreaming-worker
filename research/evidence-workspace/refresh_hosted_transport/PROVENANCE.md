# Pinned research transport donor

Source: TeaShaman-cyber/theseus-model-usage-lab,
commit 8fdb2d0373ac475c3c01752d7df3e6b42e54280d,
research/deepseek-harness/. MIT license retained.

Original SHA256:

- network_deadline.py e3c04b7c2803ca1714ab695cb35f4d5beace0e7a0253656795e77a2898929699
- response_journal.py 262eba45c352c512548302c231cd681fffc68006dc1c4d9b370487a0113f60b9
- stream_evidence.py 31d0e2067c273a5c3bb6640509e3a47f2a740d90582b24466b765931d83c8463
- wire_debug.py 660c1248047cd0d125066f38485ed36f9d7f8286ecf050d5ee5954acf127c280
- LICENSE 94ee81dbfaaef731d06b223007bedea134a9e69668c6a2c85af09af16ead8880

Only donor change: package-relative wire_debug import in network_deadline.py.
Research wrapper selects an explicit 32 MiB stream and line bound rather
than the donor's historical 2 MiB default. Existing custody bounds remain.
See Model Usage Lab #30/#32/#34 and donor family_calibration.py. No
production adapter or DSH agent loop is copied.
