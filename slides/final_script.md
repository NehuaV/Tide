# Final Team Speaking Script — Storytelling Edition (DAFD Project 3: Tide)

**Target rehearsal duration:** ~14 minutes (leaves ~1 min live speaking buffer for the 15-minute slot; ~4m 40s per speaker)  
**Deck:** `slides/final_presentation.pdf` (16 main slides + 6 Q&A backups)

---

## Act I — Member 1: Normal Traffic & Calibration `[0:00 – 4:40]`

### Slide 1 — The Question: Can We Trust Fraud Models Evaluated on Tide? `[0:00 – 0:45]`
"Banks cannot share real money-laundering logs because of strict banking secrecy—and even when they try, they miss undetected criminals. So researchers rely on synthetic generators like **Tide**. That creates a serious risk: a detector that scores 99% on Tide might just be re-learning Tide's own hardcoded assumptions.

So today we ask one question: **Should you trust a fraud model evaluated on Tide?** Instead of just summarizing the paper, we audited the code and ran controlled experiments across three acts—starting with normal traffic, moving to hidden fraud, and ending under the hood of the engine. Everything ties back to our 8,000-person baseline: 6.39 million transactions where roughly **1 in 1,000** is laundering."

### Slide 2 — Normal Traffic Uses 11 Patterns — Including 7 Anti-Cheating Decoys `[0:45 – 1:40]`
"First: how does Tide fake normal banking? It combines **11 weighted background patterns**. On the left are four everyday drivers—especially random payments, where 80% of spending flows toward popular business hubs, plus fraudster camouflage so launderers also buy groceries and pay rent.

On the right is Tide's smartest idea: **seven counter-leakage decoys**. If only criminals split deposits just below \$10,000, any trivial if-statement would catch them. So Tide injects legitimate cash operations, bursts, chains, and normal deposits between \$7,500 and \$9,999. Keep your eye on the bottom box—it's our first big clue: each pattern gets a fixed slice of the budget, and if its users hit their cap early, **the leftover budget is never given to anyone else**."

### Slide 3 — Amounts Match U.S. Fed Data — Except Deposits & Mixed Currencies `[1:40 – 2:35]`
"*(Point to the orange log-normal curves)* How realistic are the amounts? Tide calibrates payments, transfers, and withdrawals against the **2022 U.S. Federal Reserve Payments Study** and U.S. wage data. Across our 8,000-person run, empirical medians match Paper Table 4 almost dollar-for-dollar: \$46 payments, \$212 transfers, \$220 deposits, and \$130 withdrawals. Look closely at those little spikes near \$10, \$20, and the grey band just under \$10,000—that's ATM rounding and the structuring decoys at work.

Two honest caveats: incoming **cash deposits** aren't in the Fed study, so they're an unvalidated modeling assumption; and with exchange-rate conversion disabled, Euros (30%), Pounds, Dollars, and Swiss Francs all sit on one unconverted numerical scale."

### Slide 4 — Surprise #1: Daily Rate Does Nothing Until the Fraud Cap Is Off `[2:35 – 3:45]`
"*(Guide the eye to the top three blue bars first, then the orange bar, then the bottom two purple bars)* Here is **Surprise #1**. We ran seven controlled 1,000-person experiments changing one config knob at a time.

Look at the top three blue bars—Experiments A, B, and C. We halved the daily transaction rate to 1, kept it at 2, and doubled it to 4. The dataset size barely budged: **783,000 transactions every time**! Why? Because when `target_fraud_ratio = 0.05%` is active, it overrides the daily rate. Only when we turned that cap off in the bottom purple bars (F and G) did doubling the rate nearly double volume—from 481k to 838k.

And look at the bright orange bar (Experiment E): when we turned *off* all seven counter-leakage decoys, total transactions actually **jumped 61%** to 1.26 million! Because removing low-volume decoys handed their budget slice to higher-capacity generators."

### Slide 5 — Calibration Verdict: Structuring Is Hidden, But Transfers Still Leak `[3:45 – 4:40]`
"So what's the verdict on normal traffic? The counter-leakage decoys genuinely work against naive threshold rules: 5% of legitimate deposits land in the \$7k–\$10k structuring band, which means a simple rule triggers **600 false alarms for every real launderer**.

Yet one big signal still leaks: **0.80%** of transfers are fraudulent versus **0.00%** of payments—though shifting more normal traffic into transfers (Experiment D) cuts that leakage in half. And remember that budget clue: normal traffic never even fills its budget, which turns out to explain a huge mystery in how Tide injects fraud. Over to Member 2."

---

## Act II — Member 2: Hidden Fraud & Code Audit `[4:40 – 9:30]`

### Slide 6 — Risk Score Acts as a Pool Filter, Not a Fraud Probability `[4:40 – 5:35]`
"Thanks. In Act II we look at who launders money and how Tide injects fraud.

At the top is Paper Equation 2: every person and business gets a linear risk score based on business type, jurisdiction, age, occupation, and company size. *(Trace the pipeline left to right)* You might assume a higher score means a higher probability of being picked—but auditing the code shows the score only acts as a **coarse pool filter**. Tide assigns entities to 10 clusters, builds a 40% high-risk / 60% general list, and picks the *first* entity that satisfies structural constraints.

Three quiet quirks stood out: **16 of 24 countries** are flagged high-risk (two-thirds of everyone), the configured `1.0` risk cap never binds (scores peak at 0.60), and a config field called `base_fraud_probability` is never even read by the code. Keep those 10 pre-computed clusters in mind—Member 3 will show how much speed they buy."

### Slide 7 — Five Laundering Typologies — Two Hidden Code Quirks Found `[5:35 – 6:35]`
"*(Gesture across the five mini-graphs at the top)* Tide models five textbook AML typologies—shown here directly from our baseline dataset, flowing left-to-right from cash/source (purple), through core accounts (blue) and layering hops (yellow), to destinations (green).

We ran an observable constraint audit on all 180 injected instances. Repeated Overseas, U-Turn, and Synchronised passed every checkable count, period, window, and return-ratio rule. But our audit caught **two hidden code quirks** highlighted in orange: `FrontBusinessActivity` reads legacy code keys (`5–15` deposits) instead of the config's `8–20` (so only **24 of 34** match the config), and in `RapidFundMovement`, all **35 instances** record a cash withdrawal before the final non-layering inflow arrives."

### Slide 8 — Extra Layering Hits 3 Patterns — and Inflates Fraud Nodes 3.5× `[6:35 – 7:30]`
"*(Point to the bar chart on the left)* Next we swept extra multi-hop layering from off, to default 2–5 hops, to deep 4–8 hops. As you can see visually, extra layering multiplies transactions **only for three patterns**—Overseas, Rapid Movement, and Front Business—while U-Turn already has an inherent loop and Synchronised has none.

*(Point to the orange card on the right)* Even more important for graph-learning researchers is **node labelling**: original Tide marks *every* endpoint of a fraud edge as fraudulent—including the **global cash system account** and every randomly picked layering mule! That labels **15.3%** of all nodes as fraudulent. When we isolate a core-only label rule in our comparison wrapper, fraud nodes drop 3.5× down to **4.4%**."

### Slide 9 — Surprise #2: Realized Fraud Is 2× Target Because Budget Stays Half-Empty `[7:30 – 8:35]`
"Here is **Surprise #2**. At 8,000 individuals, our original runs closely reproduce Paper Table 6: **0.102%** illicit in Low-Illicit and **0.185%** in High-Illicit. Yet the config targets are **0.05%** and **0.09%**—half as high!

*(Point to the right-hand panel)* Look at the gap between the blue requested-budget line and the orange surviving-background line. On our 8k baseline, Tide budgets **15.36 million** background transactions, but the 11 generators stop at **8.16 million**—just **53% full**—because of the non-redistributed slices Member 1 explained! Even when we keep 100% of parallel edges in an isolated multigraph run, realized fraud is already **0.094%** before a single edge is overwritten; overwrites add just **0.008 percentage points**."

### Slide 10 — Clustered Intermediaries Lower Node Homophily — Not Edge Homophily `[8:35 – 9:30]`
"Finally, Tide lets users tune graph homophily—how strongly fraud connects to fraud. Look at the left column (the paper's 8k presets): node-label and edge-label homophily actually move in **opposite directions** because multiple settings change at once, and the `0.70` score cutoff in the high preset matches zero accounts.

In our controlled 2k factorial sweep on the right, routing layering through **clustered intermediaries** consistently lowers node-label homophily from ~0.54 to ~0.47 while edge homophily stays flat near 0.0019. So we've seen risk clusters, over-broad labels, and graph edges—now Member 3 will take us under the hood to see how Tide stores this network and whether it scales."

---

## Act III — Member 3: The Engine, Scaling & Final Verdict `[9:30 – 14:15]`

### Slide 11 — One Graph Stores Everything — Silently Overwriting 1 in 5 Payments `[9:30 – 10:15]`
"*(Gesture across top diagram)* Thanks. Under the hood, Tide puts everything into a single directed graph: 8,000 individuals and 1,142 businesses link to 27,500 accounts via static **ownership** edges, and 6.39 million timestamped **transactions** flow between accounts, with 24 banks providing country and currency metadata.

Below are the two engineering choices that define Tide. On the left is a smart choice: pre-building those risk buckets once in 0.1 seconds gives instant $O(1)$ lookup—**821 times faster** than scanning customers. On the right is a costly quirk (**Surprise #3a**): Tide uses a **simple directed graph** allowing at most one edge per account pair. If Account A pays Account B in January and again in December, **December silently erases January**—wiping out roughly **1 in 5 transactions (21%)** and **15% of fraud edges**."

### Slide 12 — Risk Buckets Are 821× Faster — But Camouflage Hides an O(N²) Trap `[10:15 – 11:05]`
"*(Point to the table, then the right chart)* Walking through algorithmic complexity—all running sequentially on **one CPU core** for determinism—entity creation and risk mapping finish in a second, and the right chart shows the **821×** clustering payoff: 180 queries drop from 8 seconds to under 10 milliseconds.

Normal traffic takes $O(T \log T)$, *except* for one hidden **$O(N^2)$ trap** that links straight back to Member 2: fraudster camouflage shuffles the *entire* list of 31,000 legitimate accounts once per fraud-labelled account. Because over-broad labels inflate that list **3.4×**, Tide runs 3,564 full shuffles at 8k—and doubling the population quadruples shuffle work."

### Slide 13 — Surprise #3: Scaling Is Linear Past 11M — Paper's Curve Was Laptop Swap `[11:05 – 11:55]`
"*(Point to panel a, then panel b)* To verify scalability against Paper Tables 23–24, we replicated the exact H2 benchmark up to **20,000 individuals**—**11.3 million elements**, surpassing the paper's 10.2 million.

On the left, without an 8 GB RAM bottleneck, runtime scales near-linearly at slope **1.08**, finishing 11.3M elements in **109 seconds**—faster than the paper's 10.2M in 120 seconds. On the right is the real reveal: the paper reported sub-linear memory (slope 0.63) because physical RAM on their 8 GB MacBook Air hit a **3.7 GB ceiling** as macOS swapped to disk. On 32 GB, true memory climbs **strictly linearly** to **8.9 GB**. On the full 1-year 8k config, runtime hits **171 seconds** and **8.5 GB**."

### Slide 14 — Background & CSV Take 78% — Fixing 3 Bottlenecks Gives 1.85× Speedup `[11:55 – 12:45]`
"*(Point to panel a, then panel b)* Where do those 171 seconds and 8.5 GB go? Background generation and writing 12.8 million CSV rows eat **78% of runtime**, while all 180 fraud patterns take just **2%**. We also caught a pure memory bug: after writing CSVs, Tide copies the entire graph for optional GraphML/Gpickle exports even when both are disabled—adding **25 seconds** and **+3.7 GB**, almost doubling RAM.

Testing three strictly **non-breaking** fixes—skipping that unused copy, faster log-normal math, and buffered CSV writes—cut runtime from **171 down to 92 seconds** (**1.85× faster, 38% less RAM**) with **100% byte-for-byte identical outputs**."

### Slide 15 — Our 8k Dataset Matches Paper Tables 4–6 (and Catches a 2.8× Stats Bug) `[12:45 – 13:30]`
"Here is the default 8k dataset we generated and submitted: an exact **36,629-node** match to Paper Table 6, **6.39 million** transactions, **0.10%** fraud (984:1), and **100% reproducible CSVs**. On the left, fraud shifts right in amount yet overlaps heavily in the \$7k–\$10k band. On the right, removing the artifactual global cash node (degree 41,630), fraud-labelled accounts are still busier than average—keeping Member 2's layering caveat in mind. One final audit catch: Tide's bundled statistics script double-counts active accounts, overstating mean degree **2.8×** (1,280 vs. true **464**)."

### Slide 16 — Verdict: Strong Testbed — If You Account for Assumptions & Code Quirks `[13:30 – 14:15]`
"So back to our opening question: **Can we trust fraud models evaluated on Tide?**

On the modeling side, privacy bars validation against real AML ground truth—creating **assumption circularity** alongside U.S.-centric priors, unvalidated deposits, and 0.80% transfer leakage. On the code side, our three acts exposed a 53% budget underfill, 21% simple-graph overwrites, 3.5× fraud-node label inflation, FBA/RFM quirks, an unused +3.7 GB copy, an $O(N^2)$ shuffle, and a 2.8× degree script bug.

Our verdict is simple: **use Tide as a reproducible, configurable stress test—never as proof of real-world AML performance.** Thank you—we're ready for your questions, and we have backup slides with full details for all three parts."

---

## Q&A Backup Map (`Backup A–F`)
- **Backup A (M1):** Baseline 8k Table 4/5 numbers + unconverted currency mix + full `Exp A–G` metrics.
- **Backup B (M2):** `plots/m2_fix_ab.pdf` + 1-at-a-time isolated wrapper Fix A/B table (`Original` vs. `multigraph`, `label_rule`, `risk_base`, `fba_cycles`, `age_clusters`, `all`).
- **Backup C (M2):** E6 Partial Observable Compliance Audit & Findings `F1–F13` (`file:line` map).
- **Backup D (M3):** `plots/slide_backup_collisions.pdf` — parallel edges (`0.102% → 0.094–0.110%`) & fixing the $N^2$ shuffle (`74 s`, `KS p=1.00`).
- **Backup E (M3):** `plots/slide_backup_struct_parallel.pdf` — `40 B` struct (`0.26–0.38 GB` vs. `4.8 GB` Python graph) & 8-core Amdahl ceiling (`~31 s` vs. `~16 s`).
- **Backup F (M3):** Exact 40-byte aligned record TikZ layout, Amdahl stage split, and Member 3 code audit reference.
