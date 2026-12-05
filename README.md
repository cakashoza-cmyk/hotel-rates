# India Hotel Rates — benchmark a proposal's room rate & occupancy

Public, zero-cost GitHub Pages site (`/docs`): interactive India map, category selector, city panel (3 source layers, shown separately), table + CSV, and a client-side "Check a proposal" box.

* **Layer 1** — achieved ADR/occupancy from free industry reports (Hotelivate-Savills 2026 T&O; HVS ANAROCK 2025 overview — national only). Branded/chain hotels.
* **Layer 2** — achieved ARR/occupancy from listed companies' investor presentations (Lemon Tree, SAMHI, Juniper, Chalet; IHCL national only).
* **Layer 3** — *advertised asking rates* (Cleartrip, Booking.com; optional MakeMyTrip browser sample). Seasonal, usually above achieved, **not for the realistic case**. Star categories are self-declared by platforms, not Ministry of Tourism classification.

Never blended; unsupported city × category = `Unknown` (never zero/interpolated). No paid sources (STR, FHRAI-Horwath). No LLM-generated numbers.

## Refresh
* Asking rates, monthly: `scripts/refresh_asking.sh` on a machine with Chrome + `playwright` (not run in GitHub Actions — platforms may block datacentre IPs; not verified headless there).
* Optional MakeMyTrip sample: put `research/raw/mmt/mmt_sample.json` (records of `{city, star, date, prices:[…]}`) and run `python3 scripts/build_data.py`.
* Reports: update by hand yearly — edit the transcribed figures in `scripts/build_data.py` (page refs are in the file).

Educational tool; not valuation, rating or credit advice.
