---
marp: true
title: Google Step Up Challenge - Data Science Route
theme: default
paginate: true
---

# Gemini Pro Student Campaign

Data-driven strategy from historic performance + brand lift + creative testing.

- Budget: $10,000,000
- Duration: 8 weeks
- Candidate markets (from data): SA, EG, DE

---

## Insight 1: Search is the signup efficiency engine

- Best CPA channel overall: `Search` at ~5.76 USD/signup
- Social + YouTube deliver mid CPA (~14.22 / ~14.26)
- Display is cheapest reach (low CPM/CPR) but weakest for direct signups (highest CPA)

![CPA by channel](outputs/figures/cpa_by_channel.png)

---

## Insight 2: SA + EG over-index on signups (vs UK + DE)

- Conversion per reach is highest in `SA` and `EG`
- UK + DE are expensive for signups in the historic set (higher CPA, lower conversion per reach)

![CPA heatmap](outputs/figures/strategist_cpa_heatmap.png)

---

## Insight 3: Brand lift is reliable on YouTube + Social

- Significant studies: 40/48 (83%)
- Significance rate: Display ~50%; Social/YouTube 100%
- Median CPLU (lower is better):
  - YouTube: 0.28
  - Social: 0.29
  - Display: 0.62

![CPLU by channel](outputs/figures/cplu_by_channel.png)

---

## Insight 4: Best lift efficiency comes from SA/EG on YouTube/Social

Top lowest CPLU examples (significant only):

| Campaign | Market | Channel | CPLU | Absolute lift |
|---|---:|---:|---:|---:|
| BackToSchool_23 | EG | YouTube | 0.22 | 0.154 |
| NewYear_24 | SA | Social | 0.22 | 0.153 |
| BackToSchool_23 | SA | YouTube | 0.23 | 0.155 |
| ExamPrep_23 | SA | YouTube | 0.24 | 0.148 |
| BackToSchool_23 | SA | Social | 0.24 | 0.149 |
Interpretation: prioritize platforms/markets that produce statistically significant lift at low CPLU.

---

## Insight 5: Creative testing says "Life Hack" wins for 18-24

- Highest avg consideration lift (18-24): `Life Hack` (9.99 points)
- Also strong on awareness and purchase intent across markets/channels in the test set

![Creative consideration lift](outputs/figures/creative_consideration_18_24.png)

---

# Recommended 8-Week Plan

### Markets picked to maximize lift + signups: **SA + EG + DE**
- **SA + EG** deliver the strongest historic signup propensity and the lowest CPLU in significant brand lift studies.
- **DE** adds scalable EU reach with competitive lift efficiency on YouTube/Social.
`From Insight 2`
### Media Channel roles:
- **YouTube:** primary storytelling + broad student reach; drives statistically reliable consideration lift.
- **Social:** fast iteration + creator-style cutdowns; strong lift performance and efficient CPLU.
- **Search:** converts intent into Gemini Pro sign-ups; lowest CPA channel historically.
- **Display:** retargeting + sequential messaging; used tactically (not a primary lift driver).

---
## Audience Size + Media Consumption 

We size markets and channel priorities using a data-native proxy:

- **Audience scale:** historic reach volume in each market
- **Consumption behavior:** which channels deliver reach most efficiently per market

![Reach share](outputs/figures/strategist_reach_share.png)

---

## Budget Allocation

- **55%** YouTube + Social (consideration)
- **35%** Search (sign-ups)
- **10%** Display (retarget / frequency)

![Budget allocation](outputs/figures/strategist_budget_allocation.png)


---
## Creative Focus: What Students Respond To

Select **Life Hack** as the lead creative for 18-24.
- Highest average consideration lift in 18–24 testing: **9.99 points**
- Use **Coding Help** as the challenger creative to protect performance and sustain novelty. with message like below to capture interest
	- "Get more done, faster" (study productivity)
	- "Smarter research" (exams + assignments)
	- "Try it now" (clear trial/offer CTA)
## Measurement Plan
- Always-on conversion tracking + weekly CPA by market/channel.
- Brand lift studies on YouTube + Social; act only on statistically significant results (p < 0.05).
- Weekly CPLU leaderboard to reallocate budget toward the most efficient lift.

---
## Tactics That Make This Plan Work

- **Sequencing:** 
  YouTube awareness → Social proof/creator cutdowns → Search capture → Display retarget.
- **Audience:** prioritize 18–24; expand to 25–34 with the same creative system.
- **Landing:** single, fast signup flow; align keyword themes to creative message pillars.
- **Experimentation:** 70/20/10 (core/winners/test) creative rotation per market.
