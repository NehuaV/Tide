# Storytelling Plan — Auditing Tide (15-Minute Team Presentation)

**Target runtime:** **14m 15s** (leaves ~45 s live buffer inside the **15:00 maximum**; equal 3-speaker split: `4m 40s` M1 + `4m 45s` M2 + `4m 50s` M3)  
**Target deck:** `slides/presentation.pdf` (**13 main slides** + Title slide + **7 Q&A Backup slides** = 21 pages)  
**Speaking script:** `slides/presentation_script.md`

---

## 1. Story Spine (SCQA Framework)

- **Situation:** Banking secrecy and privacy regulations lock away real anti-money-laundering (AML) transaction logs. Researchers therefore evaluate detection algorithms on synthetic financial networks such as **Tide** (*van den Beukel et al., 2026*).
- **Complication:** A synthetic generator encodes its authors' assumptions about legitimate finance and criminal behavior. If a generator leaks obvious shortcuts, distorts graph structure, or harbors silent implementation bugs, a detector scoring 99% on Tide may simply be reverse-engineering the simulator rather than learning real crime.
- **Central Question:** **"Inside a Fake Financial World: Can We Trust Fraud Models Evaluated on Tide?"**
- **Earned Answer (Slide 13):** **Use Tide as a reproducible, configurable stress test — never as proof of real-world AML performance.**

Instead of presenting three disconnected paper summaries, the team leads the audience through a **three-act code and data audit** anchored to one shared **8,000-individual baseline** (`36,629` nodes, `6.39M` transactions, `0.10%` illicit — roughly **1 in 1,000**). Each speaker plants a concrete clue that the *next* speaker pays off, turning implementation technicalities into narrative "Aha!" moments.

---

## 2. Three-Act Arc & Causal Breadcrumbs

### Act I — Member 1: Building the Normal World (`0:00 – 4:40`, Slides 1–4)
*Question:* **Do normal transactions look real — and do generator knobs behave as expected?**

| Slide | Time | Cumulative | Headline Assertion | Narrative Role & Audience Payoff |
| :--- | :---: | :---: | :--- | :--- |
| **Title** | 0:05 | 0:05 | *Inside a Fake Financial World: Auditing Tide* | Establish theme and team ownership immediately. |
| **1/13** | 0:45 | 0:50 | *Real AML Data Is Locked Away — Does Tide Build a Realistic Substitute?* | Hook with the banking-secrecy dilemma, assumption circularity risk (`DAFD_Project_3` [3]), 3-Act map, and 8k baseline anchor. |
| **2/13** | 1:05 | 1:55 | *Normal Traffic Mixes 4 Everyday Drivers with 7 Anti-Cheating Decoys* | Explain 11 patterns (`0.76` core + `0.72` counter-leakage), show why naive `\$10k` rules fail (`600:1` false alarms), and plant **Clue #1** (*unused per-pattern budget slots are never redistributed*). |
| **3/13** | 1:20 | 3:15 | *Amounts Match U.S. Fed Data — With Two Honest Calibration Gaps* | Show strong Table 4–5 alignment (`\$46 / \$212 / \$220 / \$130`, `68/12/11/8%`), then surface two caveats (unvalidated deposits, unconverted EUR/GBP/USD/CHF) plus transfer leakage (`0.80%` vs. `0.00%` payments). |
| **4/13** | 1:25 | **4:40** | *Surprise #1: Daily Rate Does Nothing Until the Fraud Cap Is Off* | Pay off Exp A–G: changing daily rate (`1, 2, 4`) keeps tx flat at `783k` under `0.05%` cap; removing 7 decoys jumps tx `+61%` (`1.26M`); turning cap OFF restores rate scaling (`481k → 838k`). **Handoff:** *"Normal traffic never fills its budget — how does Tide pick launderers and inject fraud?"* |

### Act II — Member 2: Hiding Crime Inside the World (`4:40 – 9:25`, Slides 5–8)
*Question:* **How are launderers chosen, how is crime injected, and what is the true fraud proportion?**

| Slide | Time | Cumulative | Headline Assertion | Narrative Role & Audience Payoff |
| :--- | :---: | :---: | :--- | :--- |
| **5/13** | 1:05 | 5:45 | *Risk Score Acts as a Coarse Pool Filter, Not a Fraud Probability* | Demystify Paper Eq. 2: score builds 10 static buckets, draws uniform `40/60` risk/general, takes first fit; `16/24` countries (`66%`) flagged high-risk; `1.0` cap never binds; `base_fraud_probability` unread. |
| **6/13** | 1:15 | 7:00 | *Five Laundering Schemes — Visualized Directly from Our Baseline* | Visual clarity: real baseline subgraphs (`plots/slide_m2_patterns.pdf`) + clean 3-column flow summary; flag 2 code quirks (FBA legacy `5–15` keys; RFM cash-out ordering). |
| **7/13** | 1:10 | 8:10 | *Extra Layering Hits 3 Schemes — and Inflates Fraud Nodes 3.5×* | Show `2–5` vs. `4–8` hop expansion (`0.07% → 0.38% → 0.57%`) applies only to 3 schemes, and plant **Clue #2** (*original endpoint labelling tags the global cash node + mules → `15.3%` fraud nodes vs. `4.4%` core-only*). |
| **8/13** | 1:15 | **9:25** | *Surprise #2: Realized Fraud Is 2× Target Because Budget Stays Half-Empty* | **Pay off Clue #1:** LI/HI hit `0.102% / 0.185%` (matching Table 6 `0.10% / 0.19%`) not mainly from edge collisions, but because background generators only fill `8.16M / 15.36M (53%)` — hitting `0.094%` even in a zero-overwrite multigraph (`+0.008 pp` from overwrites). **Handoff:** *"How does Tide store this graph, and does it scale?"* |

### Act III — Member 3: Under the Hood & Final Verdict (`9:25 – 14:15`, Slides 9–13)
*Question:* **What algorithmic and data-structure choices power Tide — and can we trust models evaluated on it?**

| Slide | Time | Cumulative | Headline Assertion | Narrative Role & Audience Payoff |
| :--- | :---: | :---: | :--- | :--- |
| **9/13** | 1:00 | 10:25 | *One Simple Graph Stores Everything — Silently Erasing 1 in 5 Payments* | Visual schema of Individuals/Businesses → Ownership → Accounts → Transactions, contrasting smart `$O(1)$` pre-computed buckets (`821×` faster) vs. **Surprise #3a**: simple `nx.DiGraph` overwrites `~21%` of tx and `~15%` of fraud edges (*"December erases January"*). |
| **10/13** | 0:55 | 11:20 | *Most Steps Scale Near-Linearly — Except an $O(N^2)$ Camouflage Trap* | Walk through the 6-step sequential pipeline (`170.6 s`) + clustering speedup chart; **pay off Clue #2:** over-broad fraud labels inflate the camouflage shuffle `3.4×` into `3,564` full shuffles of `30.9k` accounts, plus an unused full-graph copy at export adds `+25 s` & `+3.7 GB`. |
| **11/13** | 1:00 | 12:20 | *Surprise #3b: Scaling Is Linear Past 11M — Paper's Curve Was Laptop Swap* | Replicate H2 (`1k–20k`, `11.3M` elements in `109 s`, slope `1.08`); prove Paper's `3.7 GB` "sub-linear" memory curve was an 8 GB MacBook Air swap wall (true RAM grows linearly to `8.9 GB`). |
| **12/13** | 1:00 | 13:20 | *Our 8k Dataset Matches Paper Tables 4–6 — and Catches a 2.8× Stats Bug* | Present the submitted 8k deliverable (`36,629` nodes, `6.39M` tx, `0.10%` illicit, `984:1`, 100% deterministic CSVs), amount/degree distributions (excluding global cash hub `41.6k`), and note the `2.8×` active-account degree bug (`1,280` vs. true `464`). |
| **13/13** | 0:55 | **14:15** | *Verdict: A Strong Stress Test — Never Proof of Real-World AML Performance* | Synthesize successes vs. modeling + code audit findings, directly answering Slide 1's opening question and opening the 10-minute Q&A. |

---

## 3. Editorial Cuts & Clutter Removal (Why 13 Main Slides Instead of 16)

To keep every slide airy (≤2 visual regions, ≥30% whitespace, ≥13–14 pt readable takeaways) and comfortably under **15 minutes** without rushing:

1. **Merged Old Slide 5 ("Calibration Verdict") into Slides 2 & 3:** Instead of repeating `600:1` structuring false alarms and `0.80%` transfer leakage on a separate recap slide, each point sits right next to the evidence where the audience sees it (`600:1` alongside the structuring decoy on Slide 2; `0.80% vs. 0.00%` transfer leakage alongside the amount/type distributions on Slide 3).
2. **Moved Confounded Homophily (`m2_homophily.pdf`) → `Backup C`:** Explaining why 8k `E4` vs. 2k `E4b` move differently takes ~75 seconds of caveats that derail the tight Clue #1 → Surprise #2 momentum. Mentioning label inflation (`15.3% → 4.4%`) on Slide 7 preserves the graph-ML insight cleanly, while `Backup C` answers any homophily Q&A directly.
3. **Moved Dense E6 Audit Fractions & `F1–F13` `file:line` Map → `Backup D`:** Slide 6 keeps a crisp 3-column flow table plus a 1-line callout of the two real quirks (`FBA` legacy keys, `RFM` cash-out before last inflow); all 8 pass-rate rows and exact source lines live in `Backup D`.
4. **Moved Runtime Breakdown Waterfall & Optimization Study (`slide3_bottlenecks_headroom.pdf`) → `Backup E`:** Instead of spending a full slide on micro-optimizations (`171 s → 92 s`, `1.85×`, `-38%` RAM), Slide 10 already captures the key engineering discovery (unused `+25 s / +3.7 GB` copy at export), while `Backup E` holds the full waterfall for engineering Q&A.
5. **Kept Edge-Collision Scaling (`Backup F`) and 40-Byte Struct / Amdahl Analysis (`Backup G`) in Appendix:** Keeps Act III laser-focused on data model, complexity, hardware swap truth, generated dataset, and final verdict.

---

## 4. Assignment Rubric Coverage (`DAFD_Project_3 (1).pdf` §2)

| Required Topic in Assignment Brief | Where Covered in Main Deck | Deep Backup for 10-Min Q&A |
| :--- | :--- | :--- |
| Model of normal (legitimate) behavior, distributions & parameters | Slides **2, 3, 4** (Act I — M1) | `Backup A` (Table 4/5/17 & `Exp A–G`) |
| How fraudulent patterns are defined, injected & in what proportion | Slides **5, 6, 7, 8** (Act II — M2) | `Backup B` (Fix A/B), `Backup C` (Homophily), `Backup D` (E6 audit) |
| Calibration & validation against real data (or lack thereof) | Slides **3, 13** (M1 + Verdict) | `Backup A` (U.S. Fed / BLS vs. deposits & currencies) |
| Computational pipeline, complexity, scalability & implementation choices | Slides **9, 10, 11** (Act III — M3) | `Backup E` (`1.85×`), `Backup F` (overwrites/shuffle), `Backup G` (40 B struct + Amdahl) |
| Generated data summary statistics & parameter sensitivity effects | Slides **4, 8, 12** (M1, M2, M3) | `Backup A`, `Backup B`, `Backup D`, `Backup F` |
| Equal contribution across 3 team members | **M1:** 4:40 · **M2:** 4:45 · **M3:** 4:50 | Coordinated Q&A ownership (`A` M1, `B–D` M2, `E–G` M3) |
