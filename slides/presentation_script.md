# Speaking Script — Inside a Fake Financial World: Auditing Tide

**Deck:** `slides/presentation.pdf` (**13 main slides** + Title + **7 Q&A Backups**)  
**Story Blueprint:** `slides/storytelling_plan.md`  
**Target Pace:** **14m 15s** (leaves ~45 s buffer inside the **15:00 maximum**)  
**Speaker Split:** **Member 1** `[0:00 – 4:40]` (`4m 40s`) · **Member 2** `[4:40 – 9:25]` (`4m 45s`) · **Member 3** `[9:25 – 14:15]` (`4m 50s`)

---

## Part 1 — Member 1: Building the Normal World `[0:00 – 4:40]`

### Title & Slide 1 — Real AML Data Is Locked Away — Does Tide Build a Realistic Substitute? `[0:00 – 0:50]`
*(Start on Title, advance cleanly to Slide 1 after greeting)*

"Good afternoon. Banking secrecy and privacy laws lock away real money-laundering logs—and even real bank datasets miss undetected criminals. So AML researchers evaluate fraud detectors on synthetic financial graphs like **Tide**.

That creates a subtle danger: if a simulator leaks shortcuts or harbors silent bugs, a model scoring 99% on it may simply be learning the generator's assumptions, not real crime.

So today we ask one question: **Can we trust fraud models evaluated on Tide?** Instead of just summarizing the paper, we audited the code and ran controlled experiments across three parts—Normal World, Hidden Crime, and Under the Hood—all anchored to one **8,000-person baseline**: 36,629 nodes, 6.39 million transactions, and **0.10% laundering**, roughly **1 in 1,000**."

### Slide 2 — Normal Traffic Mixes 4 Everyday Drivers with 7 Anti-Cheating Decoys `[0:50 – 1:55]`
"Let's start in Part 1 with normal banking. Tide generates legitimate traffic using **11 weighted background patterns**.

*(Gesture to the left card)* Four core drivers create everyday realism: random payments—where 80% of spending flows toward popular business hubs—fraudster camouflage so criminals still buy groceries, regular salaries centered at \$1,636, and rare high-value transfers up to a million dollars.

*(Gesture to the right card)* On the right is Tide's smartest defense against cheating: **seven counter-leakage decoys**. If only launderers split deposits just under \$10,000, a trivial rule would catch them. So Tide injects legitimate cash operations, bursts, chains, and normal deposits in the **\$7,500–\$9,999** window—putting 5% of legitimate deposits (35,600 in our 8k run) there and forcing **600 false alarms for every real launderer**.

*(Point to the bottom Clue #1 box)* Before we move on, keep one code quirk in mind—**Clue #1**: each of the 11 patterns gets a fixed slice of the transaction budget and stops once its eligible users hit their cap. **Unused slots are never given to other patterns.**"

### Slide 3 — Amounts Match U.S. Fed Data — With Two Honest Calibration Gaps `[1:55 – 3:15]`
"*(Point to the orange log-normal curves across the four panels)* How realistic are the dollar amounts? Tide calibrates payments, transfers, and withdrawals against the **2022 U.S. Federal Reserve Payments Study** and U.S. BLS wage data. Across our 8,000-person baseline, empirical medians match Paper Table 4 almost dollar-for-dollar—**\$46 payments, \$212 transfers, \$220 deposits, \$130 withdrawals**—and transaction-type shares match Table 5 (**68%, 12%, 11%, 8%**). Those spikes near \$10 and \$20 reflect ATM rounding, and the grey band highlights our structuring decoys just below \$10k.

*(Pause briefly and point to the orange warning phrase at the bottom)* Our audit flagged two honest calibration gaps. First, incoming **cash deposits** lack external validation in the Fed study and rest on author assumptions, while 24 institutions mix **Euros (30%), Pounds, Dollars, and Swiss Francs** on a single unconverted numerical scale. Second, almost all fraud flows through **transfers**—**0.80%** illicit—while **payments sit at 0.00%**, giving models an easy channel shortcut unless you shift more normal traffic into transfers."

### Slide 4 — Surprise #1: Daily Rate Does Nothing Until the Fraud Cap Is Off `[3:15 – 4:40]`
"*(Guide the audience top-to-bottom: blue bars first, orange bar second, purple bars last)* Here is **Surprise #1** from seven controlled 1,000-person experiments where we varied one config knob at a time.

Look at the top three blue bars—Experiments A, B, and C. We halved the daily transaction rate to 1, left it at 2, and doubled it to 4. Total dataset size barely moved: **783,000 transactions every time**. Why? Because when `target_fraud_ratio = 0.05%` is turned on, it fixes the total transaction budget and ignores your daily-rate setting. Only when we turned that fraud cap *off* in the purple bars (F and G) did doubling the rate scale volume from **481k to 838k**.

Even wilder is the bright orange bar, Experiment E: turning *off* all seven counter-leakage decoys **jumped total transactions by 61%** to 1.26 million, because removing low-capacity decoys handed their unused budget slices back to unconstrained generators. Remember **Clue #1**—because normal traffic leaves its budget half-empty, how does Tide actually inject fraud? Over to Member 2."

---

## Part 2 — Member 2: Hiding Crime Inside the World `[4:40 – 9:25]`

### Slide 5 — Risk Score Acts as a Coarse Pool Filter, Not a Fraud Probability `[4:40 – 5:45]`
"Thanks. In Part 2 we audit how Tide selects launderers and injects crime.

At the top is Paper Equation 2: every individual and business receives a linear risk score based on business type, jurisdiction, age, occupation, and company size. *(Trace the 5-step pipeline left to right)* Reading the paper, you might assume a higher score directly raises your probability of committing fraud. Checking the code shows the score is only a **coarse pool filter**: Tide groups entities into 10 static risk pools, samples a fixed **40% risk / 60% general mix** uniformly, and assigns the *first* account passing structural checks.

*(Point to the orange card)* Three quiet config-vs-code gaps appear: **16 of 24 countries** (66% of entities) are flagged high-risk, the `1.0` score cap never binds because scores peak at `0.60`, and `base_fraud_probability` in the YAML config is never even read."

### Slide 6 — Five Laundering Schemes — Visualized Directly from Our Baseline `[5:45 – 7:00]`
"*(Gesture across the 5 subgraphs at the top)* Tide injects five classic AML typologies—plotted here directly from our 8k baseline, flowing left to right from source or cash (purple), through core accounts (blue) and layering hops (yellow), to destinations (green).

*Repeated Overseas* sends periodic cross-border transfers every 7, 14, or 30 days. *Rapid Movement* consolidates inflows and cashes out near-immediately. *Front Business* mixes cash deposits across multi-bank transfers abroad. *U-Turn* cycles money through 4–8 hops returning 70–90% to the origin, and *Synchronised* coordinates 5–12 senders within three hours.

*(Point to the bottom Audit Catch box)* Auditing all 180 injected instances confirmed every checkable constraint on Overseas, U-Turn, and Synchronised—but uncovered two quiet code bugs: **Front Business** reads legacy code keys (`5–15` cycles instead of config `8–20`), and **Rapid Movement** logs the cash-out timestamp before the final non-layering inflow arrives."

### Slide 7 — Extra Layering Hits 3 Schemes — and Inflates Fraud Nodes 3.5× `[7:00 – 8:10]`
"*(Point to the left bar chart)* Next we tested Tide's extra multi-hop layering switch from off, to default `2–5` hops, to deep `4–8` hops—multiplying transaction volume **only on Overseas, Rapid Movement, and Front Business**, pushing untargeted 2k fraud share from **0.07% to 0.57%**.

*(Point to Clue #2 on the right)* Even more critical for graph neural networks is **Clue #2**: original Tide labels *every* endpoint of a fraud edge as fraudulent—tagging the **global cash system account** and every randomly picked layering intermediary! That inflates fraud-labelled nodes to **15.3%** of the entire graph. In an isolated comparison wrapper restricting labels to core pattern accounts, fraud nodes drop **3.5× down to 4.4%**. Notice how that inflated list also slows down Member 3's engine in Part 3."

### Slide 8 — Surprise #2: Realized Fraud Is 2× Target Because Budget Stays Half-Empty `[8:10 – 9:25]`
"Here is **Surprise #2**, which pays off Member 1's Clue #1. Across our 8k baseline, unmodified Tide closely reproduces Paper Table 6: **0.102%** illicit in Low-Illicit and **0.185%** in High-Illicit. Yet the config targets are **0.05%** and **0.09%**—exact half!

*(Point to the right panel)* Why is realized fraud doubled? Look at the blue requested-budget curve versus the orange surviving-background curve. On 8k, Tide sets a budget of **15.36 million** background transactions, but the 11 patterns stop at **8.16 million**—only **53% full**—because unused budget slices are never redistributed!

Even in an isolated multigraph run that keeps 100% of parallel edges with **zero overwrites**, realized fraud is already **0.094%**; edge overwrites only nudge it up by **+0.008 percentage points**. So half-empty budget slices—not collisions—explain why Tide misses its target by 2×. Over to Member 3 to look under the hood."

---

## Part 3 — Member 3: Under the Hood & Final Verdict `[9:25 – 14:15]`

### Slide 9 — One Simple Graph Stores Everything — Silently Erasing 1 in 5 Payments `[9:25 – 10:25]`
"Thanks. Under the hood, Tide puts the entire fake world into one NetworkX directed graph.

*(Trace the top diagram left to right)* Eight thousand people and 1,142 businesses connect via static **ownership** edges to 27,500 accounts, which exchange 6.39 million timestamped **transactions**, with 24 institutions serving purely as country and currency metadata.

Below are the two core design choices. On the left is smart engineering: building those 10 risk buckets once in `0.1` seconds gives instant $O(1)$ lookup during fraud injection—**821× faster** than scanning every customer.

On the right is **Surprise #3a**: Tide uses a **simple directed graph** allowing at most one edge per account pair. So if Account A pays Account B in January and again in December, **December silently overwrites January**—erasing roughly **1 in 5 payments (21%)** and **15% of fraud edges**."

### Slide 10 — Most Steps Scale Near-Linearly — Except an $O(N^2)$ Camouflage Trap `[10:25 – 11:20]`
"*(Point to the table, then the right chart)* Walking through algorithmic complexity—all running sequentially on **one CPU core** for determinism—entity creation and risk buckets take just a second, and the right chart proves that **821× lookup speedup** (`8.0` seconds down to `9.7` milliseconds).

Most of the pipeline runs near-linearly at $O(T \log T)$—with two code-audit catches. First, connecting straight back to **Clue #2**: fraudster camouflage shuffles the *entire* list of 31,000 legitimate accounts once per fraud-labelled account. Because over-broad labels inflate that list **3.4×**, Tide runs **3,564 full shuffles** at 8k, creating an **$O(N^2)$ trap** where doubling population quadruples shuffle work. Second, during export, Tide makes an **unused full-graph copy** even when GraphML and Gpickle are off, wasting **+25 seconds and +3.7 GB of RAM**."

### Slide 11 — Surprise #3b: Scaling Is Linear Past 11M — Paper's Curve Was Laptop Swap `[11:20 – 12:20]`
"*(Point to panel a, then panel b)* To verify scalability against Paper Tables 23–24, we replicated the exact H2 benchmark from 1k up to **20,000 individuals**—**11.3 million elements**, surpassing the paper's 10.2 million.

On the left, runtime scales near-linearly at slope **1.08**, finishing 11.3M elements in **109 seconds**—faster than the paper's 10.2M in 120 seconds, where their 8 GB laptop began slowing sharply.

On the right is **Surprise #3b**: the paper reported *sub-linear* memory (slope `0.63`) because their 8 GB MacBook Air hit a **3.7 GB physical-RAM ceiling** as macOS pushed the rest to disk swap. On 32 GB, true memory climbs **strictly linearly** (`~0.85 KB/element`) to **8.9 GB**. On our full 1-year 8k run, Tide takes **171 seconds** and **8.5 GB**—and three verified non-breaking fixes cut that to **92 seconds** and **5.2 GB** with byte-identical outputs *(Backup E)*."

### Slide 12 — Our 8k Dataset Matches Paper Tables 4–6 — and Catches a 2.8× Stats Bug `[12:20 – 13:20]`
"Here is the 8,000-person dataset we generated and verified for submission: an exact **36,629-node** match to Paper Table 6, **6.39 million** transactions, **0.10%** illicit (984:1), and **100% deterministic CSVs** for the same random seed.

On the left, fraudulent transactions shift toward larger amounts yet still overlap normal traffic heavily in the \$7k–\$10k structuring band. On the right, once we exclude the artifactual global cash hub (degree 41,630), fraud-labelled accounts remain visibly busier than legitimate ones—though remember Clue #2's layering-mule inflation. One final audit catch: Tide's bundled statistics script double-counts active accounts, overstating mean degree **2.8×** (`1,280` vs. true `464`)."

### Slide 13 — Verdict: A Strong Stress Test — Never Proof of Real-World AML Performance `[13:20 – 14:15]`
"So let's return to Slide 1's question: **Can we trust fraud models evaluated on Tide?**

On the left, Tide succeeds as a structured testbed: realistic U.S. amount distributions, structuring decoys causing 600:1 false alarms, five tunable laundering topologies, near-linear scaling past 11 million elements, and 100% deterministic exports.

On the right is what every auditor must account for before trusting a detector's score: **assumption circularity** with no real AML ground truth, unconverted currencies and 0.80% transfer leakage, a 53% budget underfill that doubles target fraud, 21% simple-graph edge overwrites, 3.5× fraud-node label inflation, and engineering traps like the $O(N^2)$ shuffle and +3.7 GB dead copy.

*(Pause 1 second)* Our verdict is clear: **use Tide as a reproducible, configurable stress test—never as standalone proof of real-world AML performance.** Thank you, and we welcome your questions."

---

## Q&A Backup Cheat Sheet (`Backup A–G`)

| Anticipated Question | Slide to Jump To | Core Evidence to Cite |
| :--- | :--- | :--- |
| Exact medians, shares, currency mix, or `Exp A–G` table? | **Backup A (M1)** | Matches Table 4/5 (`\$46/\$212/\$220/\$130`); `EUR 30.1%`; `Exp A–G` counts |
| What happens if we actually fix each M2 code quirk? | **Backup B (M2)** | `Multigraph` keeps 8.17M tx & stays `0.094%`; `label_rule` drops fraud nodes `15.3% → 4.4%` |
| How do Tide's homophily presets actually behave? | **Backup C (M2)** | Confounded `8k E4` vs. controlled `2k E4b`; clustered hops lower node homophily `0.54 → 0.47` |
| Exact constraint pass rates & `file:line` bugs for patterns? | **Backup D (M2)** | `24/34` FBA (`front_business_activity.py:143`); `35/35` RFM ordering; `F1–F13` |
| How did you achieve the `1.85×` (`171 s → 92 s`) speedup? | **Backup E (M3)** | Skip dead copy (`-25 s, -3.3 GB`), faster math (`-19 s`), buffered CSV (`-35 s`), identical hashes |
| Does keeping parallel edges break Table 6's fraud rate? | **Backup F (M3)** | Fraud rate stays near `~0.10%` (`0.094–0.110%`); fixing $O(N^2)$ shuffle cuts time `92 s → 74 s` |
| Why does Python need `4.8 GB` RAM & what is the multi-core ceiling? | **Backup G (M3)** | `740 B/tx` Python vs. `40 B` struct (`0.26–0.38 GB`); 8-core split-by-account ceiling `~16 s (5.6×)` |
