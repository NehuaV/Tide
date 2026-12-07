# Member 3 Speaking Script — DAFD Project 3 (Tide)

**Target duration:** ~4 minutes 50 seconds (~670 words at ~138 words/min)  
**Slides:** `slides/member3_slides.pdf` (6 main slides + 3 Q&A backups)

---

## Slide 1 — Data Model, Risk Mapping & Graph Storage `[0:00 – 0:45]`

*(Gesture across the top full-width diagram)*  
"To wrap up, I'll walk through how Tide represents financial networks, its generation steps and complexity, how well it scales, what our generated dataset looks like, and the key limitations.

At the top is Tide's data model. On the left, **8,000 individuals** and **1,142 businesses** connect to **27,500 bank and cash accounts** through static **ownership** links. Money then flows between accounts as timestamped **transaction** edges carrying amount, type, time, and a fraud flag, while 24 institutions supply country and currency metadata.

*(Point to the bottom-left blue card, then bottom-right orange card)*  
Below are the two design choices that govern performance and data fidelity. On the left, Tide pre-maps all 9,100 entities into **risk buckets** — built once in 0.1 seconds — giving instant $O(1)$ candidate lookup for every fraud pattern, **821 times faster** than scanning the graph. On the right, Tide stores transactions in a **simple directed graph**, keeping **at most one edge per account pair**: if Account A pays Account B in January and again in December, December silently overwrites January — erasing about **21% of transactions** and **15% of fraud edges**."

---

## Slide 2 — Generation Steps & Algorithmic Complexity `[0:45 – 1:35]`

*(Point to the table on the left)*  
"Here is how the four generation steps map to algorithmic complexity — where $N$ is entities and accounts, $P$ is the 180 fraud patterns, and $T$ is transactions — all running sequentially on **one CPU core** so the same random seed gives identical results.

Creating entities is linear $O(N)$ and building the sorted risk buckets is $O(N \log N)$ — both finish in about one second. *(Point to the chart on the right)* That upfront clustering pays off massively: it cuts 180 fraud queries from **8 seconds down to under 10 milliseconds** — **821 times faster**.

Normal background traffic across all 11 patterns takes $O(T \log T)$ to generate and sort timestamps. However, auditing the code exposed a **hidden quadratic $O(N^2)$ bottleneck** in fraudster camouflage: for every fraud-labelled account, Tide shuffles the *entire* list of legitimate accounts — and over-broad fraud labelling (including the global cash node and layering intermediaries) inflates that pool roughly 3.4 times (3,564 budget-capped shuffles at 8,000 individuals). Doubling the population from 4,000 to 8,000 **quadruples** shuffle work. At 1,000 to 20,000 individuals it is still a minor share, so scaling looks near-linear — but $O(N^2)$ will dominate at much larger scales."

---

## Slide 3 — Scalability: Ours vs. Paper (Tables 23–24) `[1:35 – 2:30]`

*(Point to panel a)*  
"To test scalability directly against Paper Tables 23 and 24, we replicated the paper's exact H2 benchmark from **1,000 up to 20,000 individuals**, averaged over three seeds.

On the left, our 32-gigabyte machine matches and extends past the paper's 10-million-element benchmark. Removing their 8-gigabyte laptop bottleneck improves the runtime slope from **1.16 down to 1.08**, finishing **11.3 million elements in 109 seconds** — faster than the paper's 10.2 million in 120 seconds, where their laptop hit heavy disk swapping.

*(Point to panel b)*  
On the right, we see why the paper reported sub-linear memory growth — slope **0.63**. On their 8-gigabyte Air, physical RAM flattened at 3.7 gigabytes as macOS moved overflow to disk. With 32 gigabytes of RAM, true memory grows **strictly linearly** to **8.9 gigabytes** — about 850 bytes per graph element.

Now, that benchmark uses a lighter 134-day config. On Tide's **full 1-year default configuration** at 8,000 individuals, runtime rises from 28 seconds to **171 seconds** and peak RAM hits **8.5 gigabytes**."

---

## Slide 4 — Default 8k Bottlenecks & Non-Breaking Audit `[2:30 – 3:20]`

*(Point to panel a)*  
"Where do those 171 seconds and 8.5 gigabytes go on the default 1-year run?

Background traffic (**84.5 seconds**) and writing 12.8 million CSV rows (**48.2 seconds**) account for **78%** of runtime, while entities, clusters, and all 180 fraud patterns combined take just **2%**.

We also found an unnecessary memory spike: after writing CSVs, Tide copies the entire graph in memory for optional GraphML and Gpickle exports even when both are turned off — adding **25 seconds** and **3.7 gigabytes of RAM**, pushing peak memory from 4.8 to 8.5 gigabytes.

*(Point to panel b)*  
To verify these bottlenecks without altering Tide's behavior, we tested three strictly **non-breaking** fixes: skipping the unused copy, speeding up log-normal sampling, and buffering CSV writes. Together they cut runtime from **171 down to 92 seconds** — **1.85 times faster** with **38% less RAM** — while producing **100% byte-for-byte identical outputs**."

---

## Slide 5 — Generated Dataset Summary (Default 8k Run) `[3:20 – 4:10]`

*(Point to top pills)*  
"Here is the default 8,000-individual dataset we generated and submitted.

It has **36,629 nodes** — an exact match to Paper Table 6 — and **6.39 million transactions**. The paper reports 7.64 million because the repository defaults to 180 fraud patterns instead of 90. Even so, the realized fraud rate is **0.10%** — a **984-to-1** imbalance matching the paper's 959-to-1 — and same-seed runs produce **100% identical CSV files**.

*(Point to the two charts)*  
Transaction shares and medians match Paper Tables 4 and 5 closely. On the left, fraud amounts shift higher (median \$2,182 vs. \$66) yet overlap heavily with legitimate traffic in the \$7k–\$10k structuring band. On the right, the network is strongly hub-and-spoke — the top 5% of accounts receive 47% of inflows — and excluding the global cash system node (degree 41,630), fraud-labelled accounts are still busier than average, though as Member 2 shows, roughly 71% of fraud-labelled nodes are layering intermediaries. One audit catch: Tide's bundled statistics script double-counts active accounts, overstating mean degree **2.8 times** (1,280 vs. true 464)."

---

## Slide 6 — Limitations & Critical Assessment `[4:10 – 4:50]`

*(Gesture left column, then right column)*  
"To conclude, Tide's limitations fall into two buckets.

On the **modeling side**, banking secrecy prevents validation against real AML ground truth, creating an **assumption circularity risk** where detectors may simply re-learn Tide's encoded rules. It also covers only five typologies without per-pattern ML breakdowns, and calibrates mainly to U.S. payment data with cash deposits left as an unvalidated assumption.

On the **engineering side**, simple-graph overwrites silently drop one in five transactions and add a mild year-end bias — while the gap between the 0.05% target and 0.10% realized fraud rate comes from an unfilled background budget, as Member 2 explained; the unused graph copy and hidden quadratic shuffle create avoidable memory and scaling traps; and minor bugs affect degree reporting and random-seeded customer names.

Overall, Tide is a strong, reproducible testbed for controlled AML research — provided detector scores are interpreted alongside both its encoded fraud assumptions and its edge-overwrite behavior. Thank you — we're happy to take questions."

---

## Quick Q&A Cheat Sheet (Backup Slides A, B & C)

- **Backup A (Overwrites & $N^2$ Shuffle):** Keeping parallel edges preserves all ~8.7M tx (`+26%`), alters degree distributions, and breaks NetworkX exports — while leaving the fraud rate near `~0.10%` (`0.102% → 0.094–0.110%`), because overwrites hit legitimate and fraud edges at similar rates (`21%` vs. `16%`). The `0.05% → 0.10%` gap comes from the 53%-filled background budget (overwrites add only `+0.0075 pp`; see Member 2). Fixing the $O(N^2)$ shuffle with $O(k)$ random sampling cuts `8k` runtime further (`92 s → 74 s`, `2.30×`, `KS p = 1.00`), changing only the random stream.
- **Backup B (Compact Struct & Multi-Core Parallelism):** Python's `nx.DiGraph` uses ~740 B/tx (`4.8 GB`); a lossless `40 B` fixed record needs `0.26 GB` flat or `0.38 GB` with a lookup index (`~12–18×` less RAM). With independent chunk random streams on 8 cores, serial single-graph merging (`25%` serial) caps speedup at `~31 s` (`2.9×`, ceiling `4×`), while splitting by source account (`6%` serial) reaches `~16 s` (`5.6×`).
- **Backup C (40 B Byte Layout & Exact Code Locations):** Exact field offsets + Amdahl stage table + file/line map (`graph_generator.py:46`, `utils/threading.py:49`, `fraudster_background.py:131`, `main.py:410-423`, `dataset_statistics.py:160`, `utils/faker_instance.py:30`).
