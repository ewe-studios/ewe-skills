# New visual work

`new-work` is the flow for a new surface or a replacement visual identity.
`PRODUCT.md` owns product truth. `DESIGN.md` owns durable visual decisions. A
surface brief keeps strategy that belongs to one route or artifact.

Extracted and adapted from Impeccable,
https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul Bakaus.
Source: `skill/reference/new-work.md`.

## When to use

Use `new-work` for a new surface, a brand expansion, or a replacement visual
world. Complete `init.md` first when `PRODUCT.md` is missing.

Do not use `new-work` for a local extension that inherits an established
surface. Do not use it to record an incumbent system. That is `document.md`.
For a chosen comp's region map, see `region-map.md`.

## 1. Decide what is already true

Read `DESIGN.md`, representative code, tokens, components, and assets.

- **Redesign.** Preserve product truth, content, function, constraints, and
  explicit brand commitments. Replace the old visual world rather than
  polishing it. The old look is evidence of what the subject is, not authority
  over what it becomes.
- **Established world.** Inherit it. A missing `DESIGN.md` does not erase a
  coherent identity already in code. Document that identity instead of
  inventing a replacement.
- **Incomplete brand.** Preserve confirmed assets and recognizable traits,
  then expand the system with the user for this surface.
- **Seeded world.** The `DESIGN.md` frontmatter names a catalog `world:` and no
  code carries it yet. The person already chose this world, so it is the
  established world even when the boot reports no visual authority. Never
  roll, re-pick, or invent a replacement. Its prose and colors are direction
  rather than finished tokens. The first build resolves them, and `document`
  records the real system afterwards.
- **No visual authority.** Create a new world with the user.

A section, component, feature, or state inside an established surface inherits
that surface. Never turn a local addition into a new identity exercise.

## 2. Ask what will change the work

Before implementation, get the user's answer through the structured question
tool when one is available. Ask two or three related questions. A precise
request needs only a compact confirmation. Skip settled facts, not the
confirmation. `DESIGN.md` settles the visual world, not this surface's purpose
or concept.

- **Persuade.** Who must act, what they should believe, and which real proof,
  content, or assets earn that belief.
- **Operate.** The task, information, important states, frequency, and
  constraints.
- **Read.** The reader's question, source material, structure, and wayfinding.
- **Experience.** What leads, how exploration unfolds, and which interaction
  or transition matters.

Across modes, ask what success looks like, what must remain untouched, and what
would make a polished result feel wrong. Never ask for CSS values or canned
aesthetic lanes. On a new or replacement world these are product questions
only. Propose no look of your own before the concept-seed step runs, because a
direction named in a question is the one the answer confirms.

## 3. Choose the right amount of invention

### Extend an existing surface

Inherit its world and composition. Resolve only the new purpose, content,
hierarchy, states, interaction, and how the addition joins the surrounding
experience. No concept tournament, and no `DESIGN.md` change unless the user
approves a durable system change.

### Create a whole surface inside an established world

Keep the visual system fixed. Derive five to seven materially different
structures from the content, task, and user behavior, ordered by resonance. For
a genuinely open whole page, screen, or flow, run:

```bash
"$LETS_DESIGN_RUNNER" concept-seed --scope surface --mode <mode>
```

The runner deals three of your structures. The dice pick which three reach the
user. That breaks the ranking rut while the user keeps a real choice. Present
them on the decision page as full cards of equal salience, the dealt lead under
a kicker that says THE ROLL, with steer and re-roll. The user locks one.

Each card declares a `kind`: `assigned` on the dealt lead, `dealt` on the other
dealt structures, and `challenger` with its `catalogId` on a challenger that
won its place. No canon card and no pick card at surface scope. The world is
settled, so every card shows composition, not identity.

On a comp-led build path with image generation, each card declares a `comp`
under `.impeccable/mocks/decision/`, generated after serving, under
`visualize.md`'s comp discipline and the mode rules the runner printed. Anchor
each comp on the established identity. On a code-led round, each card carries
an HTML sketch of the first viewport. Locking a card is the approval and sets
the build path.

Never run the script for a local extension or a precisely specified narrow
request. Shape those directly.

### Create or replace the visual world

1. Name the product's unique mechanism in one sentence, the audience's real
   scene, its cultural home, and what this first surface must prove. Note the
   page this category always ships and its predictable opposite. Both are the
   rut, kept out of the seven-candidate list.
2. From that cultural world, list seven concrete visual systems, artifacts,
   places, or rituals the audience knows by heart. Give each one line on why it
   resonates and one on how it looks. Order them by resonance. On an Operate or
   Read surface, the seven still come from anywhere in that world, never from
   the tools the audience operates. A terminal, a scope, or a control panel
   handed to a working screen comes back as a costume of that tool. On a
   Persuade or Experience surface, the tools count toward the rut: spend at
   most one candidate on them. Near-duplicates count once. When more than three
   of the seven share one material family, dig until the list spans at least
   three families.
3. Turn that material into complete directions. Each joins a reusable visual
   world to a concrete first-surface experience.
4. Run the seed:

```bash
"$LETS_DESIGN_RUNNER" concept-seed --scope direction --mode <mode>
```

Follow what it prints. No substitute and no skip. On a new or replacement
world, writing code before this runs is a contract violation. The roll is what
keeps every run from converging on the category default.

The one exception is a direction the user or brief pins whole, naming its world
and its first-surface experience both in words you can quote. Then steps 1 to 3
have nothing to derive, so there is no roll and no decision page. Confirm a pin
that only a brief file carries with the user. Record the pin under section 5.

The script assigns the direction to build and deals catalog challengers. Fuse
each challenger before judging it: the challenger supplies the form and its
system grammar, the product supplies every fact, and clarity wins conflicts.
Weigh fused challengers against the assigned direction on exactly two axes:
audience identification and product clarity. Close with a verdict per
challenger, decided before any borrowing:

- **Wins.** Beats the assigned direction on both axes. Becomes the build
  candidate.
- **Competitive.** Holds one axis. Stays a full alternate.
- **Declined.** Loses both.

A declined challenger is not spent. Name the one discipline of its system the
assigned direction lacks, and raise the assigned direction to match before
presenting it. A donation transfers ambition and system discipline, never the
challenger's clothes. A component treatment is clothes, not discipline. Write
each raise into the presented direction as its own line, named for its donor.

5. Present one direction, fully committed and already raised. Route each
   challenger by verdict. Winning and competitive challengers are full
   alternates. Declined challengers render demoted, compact, and quiet, each
   carrying its verdict and what the direction kept from it.

Add one card for your own top-ranked grounded candidate when it is not the
assigned direction, under the kicker THE PICK, with an honest risk line naming
its familiarity when true. One pick card, never two, never a ranked list. The
pick never takes the lead position.

Add re-roll with an optional one-line steer, in three registers: plain (a fresh
hand, same spread), safer (your remaining conventional grounded candidates plus
the canon), and bolder (foreign forms only, at full commitment). A user saying
"bolder" or "safer" while a direction round is open means these registers.

The standing exit: every direction round offers one quiet, permanent
alternative, the category standard, played straight. It is the user's door,
never yours. Never recommend it, never weigh it against the roll. When the
user takes it, convention becomes the commitment. Ask once for two or three
products this should sit alongside, make their craft level the bar, and execute
the canon at full fidelity.

Present the decision visually. Give every card the same anatomy: thesis,
palette, materials, first viewport, honest risk, and the challengers' case
lines. The chosen card's comp is not spent by the choice.

### The build path

An Operate or Read surface is code-led whatever the project records. Working
screens and documents come out better built than pictured. A Persuade or
Experience surface takes the recorded default from `.impeccable/config.json`
under `buildPath`. With neither, comp-led is the default when image generation
exists.

- **Comp-led.** The chosen card's comp is law. The finish review audits the
  build against it. The comp is non-optional.
- **Code-led.** No comp and no apology for it. Each card's HTML sketch is what
  the user chooses from, and the picked one is the composition the build
  matches.

### The roll: fixed algorithm

The `concept-seed` verb is not a random shuffle. Its deal is a fixed,
deterministic function of the seed key. A reader who must reproduce the roll
without the runner can compute it from these functions.

#### The dice

One unit draw is the first four bytes of SHA-256, read as an unsigned 32-bit
integer, divided by 4294967295. The salt names the draw.

```rust
// crates/context/src/concept_seed.rs:404-407
fn unit(scope: &str, salt: &str, key: &str) -> f64 {
    let d = Sha256::digest(format!("{}:{}:{}", scope, salt, key).as_bytes());
    u32::from_be_bytes([d[0], d[1], d[2], d[3]]) as f64 / 4294967295.0
}
```

#### The surface deal

The candidate count is 5 to 7. The assigned direction takes the `build_index`
slot. The other dealt slots are drawn the same way until the hand is full. The
first slot is the dealt lead.

```rust
// crates/context/src/concept_seed.rs:478-499
    let index_salt = if reroll == 0 { "index".to_string() } else { format!("index:reroll-{}", reroll) };
    let build_index = 3 + (unit(scope, &index_salt, key) * (candidate_count as f64 - 2.0)).floor() as usize;
    let mut dealt: Vec<usize> = vec![build_index];
    let want = 3.min(candidate_count);
    let mut draw = 0usize;
    while scope == "surface" && dealt.len() < want {
        let idx = 1 + (unit(scope, &format!("{}:deal-{}", index_salt, draw), key) * candidate_count as f64).floor() as usize;
        if !dealt.contains(&idx) {
            dealt.push(idx);
        }
        if draw > 64 {
            let mut f = 1;
            while dealt.len() < want {
                if !dealt.contains(&f) {
                    dealt.push(f);
                }
                f += 1;
            }
        }
        draw += 1;
    }
```

Verified against: `tests/oracle/golden/seed-surface-local.json`
(`DEALT INDICES: 4, 6, 7 (index 4 leads)`) and
`tests/oracle/golden/seed-surface-local-card-base.json`
(`DEALT INDICES: 7, 3, 6 (index 7 leads)` after `--reroll 1`; the first dealt
draw is 7, the lead, so it is skipped and the next draws are 3 and 6). A
duplicate draw is skipped, and the hand keeps the order it was drawn in.

#### The direction deal

A `--scope direction` roll assigns one direction to build. It uses the same
`build_index` formula as the surface deal, with `scope` set to `direction`:

```rust
// crates/context/src/concept_seed.rs:478-479
let index_salt = if reroll == 0 { "index".to_string() } else { format!("index:reroll-{}", reroll) };
let build_index = 3 + (unit(scope, &index_salt, key) * (candidate_count as f64 - 2.0)).floor() as usize;
```

- The candidate count is an integer from 5 to 7. `--candidate-count` sets
  it. The default is 7.
- The salt is `index` at round 0. On a re-roll it is `index:reroll-<reroll>`.
- The index is `3 + floor(unit * (candidate_count - 2))`, where `unit` is the
  dice draw for `scope:index:key` at round 0, or for
  `scope:index:reroll-<reroll>:key` on a re-roll.
- Direction scope draws no `deal-N` indices. The loop that draws them runs
  only for `surface`, so the assigned direction is the only index. The
  assigned direction is grounded candidate `build_index` of the list ordered
  by resonance.

Verified against: `tests/oracle/golden/seed-direction-local.json` pins
`ASSIGNED INDEX: 6` at round 0, and
`tests/oracle/golden/seed-direction-local-reroll.json` pins
`ASSIGNED INDEX: 3` at re-roll 1. Both used `--candidate-count 7`. The 5 to 7
range is in `crates/context/src/concept_seed.rs:472-476`, and the default of
7 is in `crates/context/src/concept_seed.rs:776`.

#### The direction challengers

A world is approved when its hydrated record has `status: "approved"`. Any
other value, such as `pending` or `rejected`, is not approved and cannot be
dealt. The seed keeps only approved records.

Verified against: `tests/fixtures/concept-catalog/concept-reviews.json` (30
records carry `status: "approved"` and 5 carry `status: "rejected"`), and
`tests/oracle/golden/seed-direction-local.json`, whose header reads
`30/35 human-approved` for the same catalog.

Approved catalog worlds are grouped by well tier. The tier is the `wellTier`
field on each hydrated concept record. A catalog well has the shape
`{ "id": string, "label": string, "tier": string, "description": string }`.
The hydrated concept record adds `familyId`, `familyLabel`, `wellId`,
`wellLabel`, `wellTier`, `status`, and `review`. `wellTier` copies the well's
`tier` value. When the well has no tier, `wellTier` is JSON null. The three
tiers are `graphic`, `interaction`, and `atmosphere`. Every tier must hold at
least one approved world, in every mode.

A mode sets a quota for each tier. Operate draws five graphic, one interaction,
and no atmosphere. Every other mode, and a request with no mode, draws two per
tier. The default is two. A tier with a quota of zero is skipped. The skipped
tier does not shift the rank index of the other tiers.

Within a tier, worlds get tickets by review rating: rating 1 gets one ticket,
rating 2 gets two, rating 3 gets two, and any other value gets two. A world
whose review breadth is `niche` gets no ticket. Worlds are ranked by digest and
picked preferring a family not yet picked from that tier.

The salt is an empty string at round 0. On a re-roll it is `:reroll-<round>`.
The tier order hashes `<scope>:<key>:tiers<salt>:<tierId>` as a hexadecimal
SHA-256 digest and sorts it in descending order. The ticket order hashes
`<scope>:<key>:challenger-<index><salt>:<id>#<ticket>` as a hexadecimal digest
and sorts it in descending order. `<index>` is the tier's position in the
ranked tier order.

```rust
// crates/context/src/catalog.rs:12
pub const WELL_TIERS: [&str; 3] = ["graphic", "interaction", "atmosphere"];
```

```rust
// crates/context/src/catalog.rs:205-221
// A catalog well: {"id", "label", "tier", "description"}.
let wells: HashMap<String, Value> = obj_get(&catalog, "wells")
    .and_then(|w| w.as_array())
    .map(|a| a.iter().filter_map(|w| s(w.get("id")).map(|id| (id.to_string(), w.clone()))).collect())
    .unwrap_or_default();
let well_key = family.get("well").and_then(|w| w.as_str()).unwrap_or("");
let well = wells.get(well_key);
let cid = s(concept.get("id")).unwrap_or("");
let review = reviews.get(cid).cloned().filter(|r| !r.is_null());
m.insert("familyId".into(), family.get("id").cloned().unwrap_or(Value::Null));
m.insert("familyLabel".into(), family.get("label").cloned().unwrap_or(Value::Null));
m.insert("wellId".into(), family.get("well").cloned().filter(|v| crate::staleness::js_truthy(v)).unwrap_or(Value::Null));
m.insert("wellLabel".into(), well.and_then(|w| w.get("label")).cloned().filter(|v| crate::staleness::js_truthy(v)).unwrap_or(Value::Null));
m.insert("wellTier".into(), well.and_then(|w| w.get("tier")).cloned().filter(|v| crate::staleness::js_truthy(v)).unwrap_or(Value::Null));
m.insert("status".into(), review.as_ref().and_then(|r| r.get("status")).cloned().filter(|v| crate::staleness::js_truthy(v)).unwrap_or(Value::String("pending".into())));
m.insert("review".into(), review.unwrap_or(Value::Null));
```

```rust
// crates/context/src/roll_selection.rs:41-43
fn review_field<'a>(v: &'a Value, key: &str) -> Option<&'a Value> {
    v.get("review").filter(|r| !r.is_null()).and_then(|r| r.get(key))
}
```

```rust
// crates/context/src/roll_selection.rs:91-93
pub const TIER_QUOTAS: [(&str, [(&str, usize); 3]); 1] =
    [("operate", [("graphic", 5), ("interaction", 1), ("atmosphere", 0)])];
const DEFAULT_TIER_QUOTA: usize = 2;
```

```rust
// crates/context/src/roll_selection.rs:132-145
fn rank_tier(pool: &[Value], salt_input: &str) -> Vec<Value> {
    let mut tickets = challenger_tickets(pool);
    if tickets.is_empty() {
        tickets = pool.iter().map(|c| Ticket { item: c.clone(), ticket: 0 }).collect();
    }
    let ranked = rank(&tickets, salt_input, |e| format!("{}#{}", s(&e.item, "id").unwrap_or(""), e.ticket));
    let mut ordered: Vec<Value> = Vec::new();
    let mut seen: HashSet<String> = HashSet::new();
    for e in ranked {
        let id = s(&e.item, "id").unwrap_or("").to_string();
        if seen.insert(id) {
            ordered.push(e.item);
        }
    }
    ordered
}
```

```rust
// crates/context/src/roll_selection.rs:208-253
let pick_round = |round: usize, excluded: &HashSet<String>| -> Vec<Value> {
    let salt = if round == 0 { String::new() } else { format!(":reroll-{}", round) };
    let tiers: Vec<String> = WELL_TIERS.iter().map(|t| t.to_string()).collect();
    let order = rank(&tiers, &format!("{}:{}:tiers{}", scope, key, salt), |t| t.clone());
    let mut picks: Vec<Value> = Vec::new();
    for (index, tier) in order.iter().enumerate() {
        // A zero-quota tier is skipped without shifting `index`, so every
        // tier's salt stays what it was.
        let quota = match &quotas {
            Some(q) => q.get(tier).copied().unwrap_or(0),
            None => DEFAULT_TIER_QUOTA,
        };
        if quota == 0 {
            continue;
        }
        let full = by_tier.get(tier).cloned().unwrap_or_default();
        // Every id dealt in an earlier round is out, in every later round.
        let fresh: Vec<Value> = full.iter()
            .filter(|c| !excluded.contains(s(c, "id").unwrap_or("")))
            .cloned().collect();
        let salt_input = format!("{}:{}:challenger-{}{}", scope, key, index, salt);
        // Reuse over starvation: only an empty unseen pool repeats a world.
        let first_pool = if fresh.is_empty() { &full } else { &fresh };
        let mut tier_picks = pick_from_families(&rank_tier(first_pool, &salt_input), quota, &[]);
        // Under a quota, a short unseen pool deals every unseen world first,
        // then tops up from worlds already shown.
        if quotas.is_some() && tier_picks.len() < quota && !fresh.is_empty() && fresh.len() < full.len() {
            let rest: Vec<Value> = full
                .iter()
                .filter(|c| !tier_picks.iter().any(|p| s(p, "id") == s(c, "id")))
                .cloned().collect();
            let more = pick_from_families(&rank_tier(&rest, &salt_input), quota - tier_picks.len(), &tier_picks);
            tier_picks.extend(more);
        }
        picks.extend(tier_picks);
    }
    picks
};

let mut excluded: HashSet<String> = HashSet::new();
let mut picks = pick_round(0, &excluded);
for round in 1..=reroll {
    for p in &picks {
        excluded.insert(s(p, "id").unwrap_or("").to_string());
    }
    picks = pick_round(round, &excluded);
}
```

Verified against: `tests/oracle/golden/seed-direction-local-reroll.json` and
`tests/oracle/golden/seed-direction-local-reroll-bolder.json` (rounds 0, 1,
and 2 share no `SOURCE ID`), `tests/fixtures/roll-quota-parity.json` (the
recorded hands for `persuade`, `read`, and `experience` at re-roll 2 hold 4
picks, because a mode without a quota does not top up), and
`crates/context/src/roll_selection.rs` test
`a_short_tier_deals_unseen_first_and_tops_up_across_families` for the Operate
top-up.

```rust
// crates/context/src/roll_selection.rs:16-30
fn rank<T: Clone>(items: &[T], input: &str, id_for: impl Fn(&T) -> String) -> Vec<T> {
    let mut scored: Vec<(T, String, String)> = items
        .iter()
        .map(|it| {
            let id = id_for(it);
            let score = sha256_hex(&format!("{}:{}", input, id));
            (it.clone(), id, score)
        })
        .collect();
    scored.sort_by(|a, b| {
        b.2.cmp(&a.2).then_with(|| locale_compare(&a.1, &b.1))
    });
    scored.into_iter().map(|(it, _, _)| it).collect()
}
```

The digest compare is a descending byte compare. The hex digests hold only
the characters `0-9` and `a-f`, so this compare equals `localeCompare` for
them. Two equal digests fall back to the id, lower id first. The id compare
is `locale_compare`:

- Punctuation sorts before an American Standard Code for Information
  Interchange (ASCII) letter or digit.
- A letter compares by its lowercase code point.
- If the lowercase keys are equal, a lowercase letter sorts before the same
  uppercase letter.

This is the International Components for Unicode (ICU) root collation order
for the ASCII path names these rolls use.

```rust
// crates/context/src/context.rs:667-683
pub fn locale_compare(a: &str, b: &str) -> std::cmp::Ordering {
    fn key(c: char) -> (u8, u32) {
        if c.is_ascii_alphanumeric() {
            (2, c.to_ascii_lowercase() as u32)
        } else if c.is_ascii_digit() {
            (2, c as u32)
        } else {
            (1, c as u32)
        }
    }
    let ka: Vec<(u8, u32)> = a.chars().map(key).collect();
    let kb: Vec<(u8, u32)> = b.chars().map(key).collect();
    ka.cmp(&kb).then_with(|| {
        // lowercase before uppercase at the tertiary level
        let la: Vec<u8> = a.chars().map(|c| if c.is_ascii_uppercase() { 1 } else { 0 }).collect();
        let lb: Vec<u8> = b.chars().map(|c| if c.is_ascii_uppercase() { 1 } else { 0 }).collect();
        la.cmp(&lb)
    })
}
```

Verified against: `tests/fixtures/roll-quota-parity.json` (136 recorded
rolls, and the parity test asserts their exact pick order), and
`crates/context/src/roll_selection.rs` test
`matches_the_js_selection_for_every_recorded_roll`. No recorded roll has two
equal digests, so no test exercises the tie-break branch; the source defines
it.

```rust
// crates/context/src/roll_selection.rs:32-39
fn tickets_for_rating(rating: Option<&Value>) -> usize {
    match rating.and_then(|r| r.as_f64()) {
        Some(x) if x == 1.0 => 1,
        Some(x) if x == 2.0 => 2,
        Some(x) if x == 3.0 => 2,
        _ => 2,
    }
}
```

```rust
// crates/context/src/roll_selection.rs:51-63
fn challenger_tickets(pool: &[Value]) -> Vec<Ticket> {
    let mut out = Vec::new();
    for c in pool {
        if review_field(c, "breadth").and_then(|b| b.as_str()) == Some("niche") {
            continue;
        }
        let n = tickets_for_rating(review_field(c, "rating"));
        for t in 0..n {
            out.push(Ticket { item: c.clone(), ticket: t });
        }
    }
    out
}
```

```rust
// crates/context/src/roll_selection.rs:108-129
fn pick_from_families(order: &[Value], count: usize, prior: &[Value]) -> Vec<Value> {
    let mut picks: Vec<Value> = Vec::new();
    let mut families: Vec<Value> = prior.iter().map(|c| c.get("familyId").cloned().unwrap_or(Value::Null)).collect();
    let id_of = |c: &Value| s(c, "id").unwrap_or("").to_string();
    while picks.len() < count {
        let picked = |c: &Value| picks.iter().any(|p| id_of(p) == id_of(c));
        let family_of = |c: &Value| c.get("familyId").cloned().unwrap_or(Value::Null);
        let next = order
            .iter()
            .find(|c| !picked(c) && !families.contains(&family_of(c)))
            .or_else(|| order.iter().find(|c| !picked(c)))
            .cloned();
        match next {
            Some(c) => {
                families.push(family_of(&c));
                picks.push(c);
            }
            None => break,
        }
    }
    picks
}
```

#### Portable algorithm

Inputs: `scope` (`surface` or `direction`), `key` (the seed key), `reroll`
(non-negative integer), `candidate_count` (5 to 7), and, for direction scope,
the approved catalog worlds.

1. The unit draw is `unit = be32(sha256("scope:salt:key")[0..4]) / 4294967295`.
   The draw is in the range 0 to 1 inclusive. It can equal 1.0, because the
   divisor is 4294967295 and not 4294967296. On the one draw that equals 1.0,
   the index formulas step one slot past the candidate list. The source has no
   clamp, so reproduce the formula exactly.
2. Surface scope. `build_index = 3 + floor(unit(scope, "index", key) *
   (candidate_count - 2))`. This is the assigned direction, the dealt lead.
3. Dealt challengers. `want = min(3, candidate_count)`. Draw
   `1 + floor(unit(scope, "index:deal-N", key) * candidate_count)` for
   `N = 0, 1, ...`, skip a duplicate index, and stop when the hand holds
   `want` indices. On a re-roll the salt becomes `index:reroll-<reroll>`.
4. Direction scope. The assigned direction uses the step 2 `build_index`
   formula with `scope` = `direction` and the same salt. Direction scope
   draws no `deal-N` indices. Keep only worlds whose `status` is `approved`.
   Drop a world whose review breadth is `niche`. Group by the `wellTier`
   field:
   `graphic`, `interaction`, or `atmosphere`. A world with no tier groups
   under null. A roll is refused when any of the three tiers holds no
   approved world.
5. Tier quota. For Operate: graphic 5, interaction 1, atmosphere 0. For every
   other mode, and for no mode: 2 per tier. A zero-quota tier is skipped
   without shifting its rank index.
6. Rank tiers by `sha256("scope:key:tiers<:reroll-N>:<tierId>")` hex,
   descending. At round 0 the salt is empty, so the string is
   `scope:key:tiers:<tierId>`.
7. Within a tier, give each world tickets by review rating: 1 gets 1, 2 gets
   2, 3 gets 2, and anything else gets 2. A world whose review breadth is
   `niche` gets no ticket. Rank the tickets by
   `sha256("scope:key:challenger-<index><:reroll-N>:<id>#<ticket>")` hex,
   descending, keeping one entry per world.
8. Pick up to the quota, preferring a family not yet picked in that tier, then
   any world not yet picked. On a re-roll, exclude every id dealt in any
   earlier round and redraw with the re-roll salt. A tier with no unseen world
   repeats from its full pool (reuse over starvation). Under a quota, a short
   unseen pool deals every unseen world first, then tops up across families. A
   mode without a quota does not top up, so its hand can hold fewer picks.
9. A roll is refused when any well tier holds no approved world, or when a
   `--register` of `safer` or `bolder` is passed without `--reroll` 1 or
   more.

Verified against: the unit boundary is fixed by
`crates/context/src/concept_seed.rs:404-407` (the divisor is 4294967295, so
the draw reaches 1.0). `tests/oracle/golden/seed-surface-local.json` pins the
deal (`DEALT INDICES: 4, 6, 7 (index 4 leads)`) for the same function at
draws below 1. No test exercises the 1.0 boundary, and the source has no
clamp.

## 4. Commit the world

Pick a color strategy before picking colors:

- **Restrained.** Neutrals tinted from the world plus one accent.
- **Committed.** One saturated color carries 30 to 60 percent of the surface.
- **Full palette.** Three or four named roles.
- **Drenched.** The surface is the color.

Persuade and Experience surfaces have permission for the bolder strategies.
Dark or light is never a default. Write one sentence of physical scene, who
uses this, where, under what light, and let it force the answer.

Choose faces like objects from the subject's world, in the mode's register.
Operate and Read surfaces are well served by system stacks and workhorse UI
faces. Persuade and Experience surfaces want faces with a point of view. These
training-data defaults mean you stopped looking: Fraunces, Playfair Display,
Cormorant, Lora, Crimson, Newsreader, Syne, Space Grotesk, Space Mono, IBM
Plex, Inter as display, DM Sans, DM Serif, Outfit, Plus Jakarta Sans, and
Instrument Sans. Naming one of these faces still needs a reason no other face
could satisfy.

Calibration: generated interfaces cluster around a few looks regardless of
subject. All are legitimate when the brief calls for them. Where the brief
leaves the aesthetic free, landing in one means the self-check failed. If
someone could guess your aesthetic from the category alone, or from category
plus avoidance, rework until neither answer is obvious. A brief-pinned world
pins the world, not its softest rendition.

## 5. Record the decision

Before code, record the chosen direction as a development-only contract under
`## Direction contract` in the relevant surface brief. Use six short blocks:

- **THESIS.** The one idea this surface owns and the category-default
  arrangement it refuses.
- **OWN-WORLD.** The palette and component language, specific enough to be
  recognizable with all content removed.
- **STORY.** What the visitor understands, believes, and does.
- **FIRST VIEWPORT.** The exact composition, what is where and at what scale,
  and where the primary action sits.
- **FORM.** The chosen form, its position on your ordered list, and the seed
  reference the runner printed, never the raw seed key.
- **FINISH.** The run's exit condition: unreviewed and undocumented is
  unfinished. The build ends with the finish review, the verdict, `DESIGN.md`,
  and every shipping raster carrying its provenance.

Never copy the direction contract into implementation source or any
browser-delivered artifact. Reviewers and documenters receive the contract
from the surface brief.

On a new or replacement world, `DESIGN.md` is written at finish, from the built
world, by the shipped documenter. A rulebook written before the build gets
defended against reality instead of describing it.

Read the existing surface brief before updating it:

```bash
"$LETS_DESIGN_RUNNER" surface-brief read <primary-target>
"$LETS_DESIGN_RUNNER" surface-brief write <primary-target> <body-file> [related-target ...]
```

After writing, read the brief once more and verify all six contract blocks and
the seed reference are present before building. Keep the brief small.

On a comp-led build, whenever any image generation is available, the locked
direction is visualized before it is built, never skipped. Load `visualize.md`
and follow it. On a code-led build the comp round is skipped by contract, never
by drift.

For `shape`, return the selected direction to `shape.md` and stop before
persistence or implementation.

## 6. Build with full commitment

Build the assigned direction, not a safer interpretation of it. The form
supplies structure, reading order, component conventions, and native motion.
The product supplies every fact. Commit every atom: navigation, buttons,
inputs, and links are rebuilt in the form's vocabulary.

### Comp-led: the comp is a measured contract

When an approved comp exists, it is a spatial contract, not a mood board. Only
the user can downgrade its authority, in explicit words. The build runs as a
state machine on disk whose gates measure the screen against the comp. Start
it once:

```bash
"$LETS_DESIGN_RUNNER" build-phase start --direction <seed reference> --artifact <entry file>
```

Then, in order, each phase closed by `"$LETS_DESIGN_RUNNER" build-phase
advance`. An exit code of 2 means the gate failed and printed why. Fix that and
advance again. Write nothing for a later phase while an earlier gate is open.

```mermaid
flowchart LR
    A[0. comps] --> B[1. spec]
    B --> C[2. plates]
    C --> D[3. hero]
    D --> E[4. sections]
    E --> F[5. motion]
    F --> G[6. responsive]
    G --> H[finish]
```

0. **Comps.** The comp round from `visualize.md`. Three compositional comps,
   each with a prompt sidecar, put in front of the user. The chosen one's
   sidecar gets `"approved": true`.

1. **Spec.** Measure the comp. Run `comp-spec --comp <comp> --grid`, write a
   coordinate grid over the comp, and name every salient region by grid span
   in a regions file. Kind `plate`, `image`, or `texture` for anything painted:
   every illustration, photograph, figure, product object, and material
   texture. Kind `text`, `control`, or `chrome` for what code draws. Every
   region carries a `note` saying what the comp shows there.

   Measure type, do not guess it. Run `font-match --measure <text region>` to
   read cap height, width class, and weight off the pixels, then
   `font-match --rank <region> --text "..."` to rank candidates. Never write a
   `chosen` face into the spec by hand. The gate accepts only what font-match
   wrote.

   A region note that describes painted material under a code kind is refused.
   A `text`, `control`, or `chrome` region larger than a quarter of the comp is
   refused. That is a column, not an element. Name each element inside it.

2. **Plates.** Every raster region ships as a plate, regenerated at asset
   resolution from its comp crop, UI text removed, at its `plate` path.
   `comp-spec --crop <id>` writes the reference. Save
   `comp-spec --plate-prompt <id>` to a prompt file, then produce the plate.
   A crop of the comp is a reference, never a shipping pixel. The approved comp
   is a fixed reference: never edit it, composite into it, or regenerate it.

   Spawn the shipped asset producer, `agents/asset_producer.md`, with the spec
   path. Without subagents, produce the plates in the current thread.

3. **Hero.** Scaffold first: `build-phase scaffold` writes the measured layout
   as CSS custom properties and a reference page. Bind the numbers to your own
   semantic structure. Build only the first viewport, at the comp's own
   dimensions, the comp's words copied verbatim. Place every plate at its spec
   box before any text or control. The gate first refuses while any plate is
   unreferenced, then runs `comp-diff` and writes side-by-side images, a
   heatmap, and one paired crop per region. It passes at 72 percent overall
   with no hard veto outstanding. Above the bar, the numeric readings become
   advisories.

   When it fails, open the region crops it lists, in order. A region scored
   `missing` needs its material. `contradicted` needs its structure re-derived
   from the spec box. `drift` is where size and spacing edits belong. After
   three failed attempts, present the first-viewport review from
   `component-review.md` instead of iterating.

4. **Sections.** Build the rest of the surface inside the spec's system. Where
   the comp does not cover a region, it inherits the recorded system.
5. **Motion.** The signature interaction, reveals, and motion, orchestrated
   once rather than scattered.
6. **Responsive.** The other viewports, and the first viewport at common
   desktop widths, not only at the comp's exact size.

### Code-led

The ambition lives in the direction contract's FIRST VIEWPORT block and the
named signature interaction. The finish reviewer audits those promises in
behavior. The chosen decision comp rides to the finish review as the critique
reference.

### Both paths

- **The first viewport is a thesis, not a header.** Demonstrate the mechanism
  immediately, at the scale the form has in life. If someone left after one
  viewport and described only a mood, the concept has not committed yet.
- **Prove, do not claim.** Show the subject doing its job. Author demonstration
  data at full fidelity and label it synthetic. Claims stay uninventable.
- **Author the assets. Never substitute chrome.** Great surfaces live on
  carefully made content. Gradients, glass, generic icon tiles, and many-vertex
  clip-path polygons where an authored asset belongs are the gap wearing
  chrome.
- **Build the form's web leverage.** When the chosen world names a technique,
  build the technique itself, not a static imitation of it.
- **Pace the scroll like a studio.** Vary density, scale, image, motion, and
  quiet inside one grammar.
- **Use real, verified imagery when the brief implies it.**
- **Author motion as material.** Give the page the form's native motion once,
  orchestrated, rather than scattered hover effects.

Preserve semantics, accessibility, performance, responsiveness, project
conventions, and working behavior.

## 7. Inspect and finish

Inspect the surface's target sizes in one batched screenshot round: desktop and
mobile on the web, the shipped device classes on a native platform. On
anything interactive, drive every interaction and reachable state and check
each for overlap and clipping.

A capture is evidence only when it is valid. Settle or disable entrance motion
first. Capture full-page shots from the document top. Then open every file once
and confirm it shows what its name claims. A malformed capture costs the whole
round.

When comparing against a reference image, enforce the visual parity gate:

- Require differing pixels percentage (`DiffPct`) under 1.0 percent (`DiffPct < 1.0%`).
- Require less than 1.0 percent Structural Similarity Index Measure (SSIM) difference (`SSIM >= 0.99`).
- Fail any capture automatically by default when `DiffPct >= 1.0%` or `SSIM < 0.99`.
- Crop each capture to the component stage before comparison.
- Render a three-panel `Reference | Actual | Visual Diff` heatmap for every comparison.
- Verify interactive states, overlays, and motion or animation frames alongside the default view.
- Never mark a story or user interface (UI) acceptance check `Pass` while `DiffPct >= 1.0%` or `SSIM < 0.99`.

After the second inspection round the build thread's polishing is over. On the
web, run the detect verb once on the changed targets, fix what is mechanical,
and pass the remaining findings to the reviewer:

```bash
"$LETS_DESIGN_RUNNER" detect --json <targets>
```

Then spawn the shipped finish reviewer, `agents/finish_reviewer.md`, fresh,
with no forked conversation history. Pass the original request, the confirmed
answers, the artifact path, the screenshot paths, the direction contract, the
hook findings, the quality-bar card and approved comp paths, the craft-floor
reference path, and on a native platform the platform reference paths. The
reviewer has no browser. Screenshots you fail to pass are checks it cannot
run.

Act on the disposition word. There are exactly four:

- **Recapture.** The evidence failed, not the build. Recapture what the return
  names, then run a full review over the new evidence.
- **Rebuild.** Fidelity failed wholesale, not in patches. Re-derive the named
  regions, produce the named assets, and send the result back for a fresh full
  review. Tell the user what is happening rather than asking permission to fix
  a failure.
- **Ship.** Nothing is owed. Report the verdict at its scope and continue to
  the documenter.
- **Fix.** Apply the material fixes in one batch, rebuild once, and recapture
  the same viewports over the same files. Send the recaptured screenshots back
  to the same reviewer for a verdict scoring each fix resolved, partial, or
  unresolved.

A rebuild and a fix round share one asset rule. A raster either round creates
or replaces is still asset work under `visualize.md` and keeps its provenance.

Report the final verdict under the reviewer's own disposition word and at its
actual scope. A verdict pass scores the listed fixes and nothing else.

After the last correction, on a new or replacement world, or an approved system
change, collect the choice `document.md` requires: show the user the existing
file and offer refresh, overwrite, or merge. Then spawn the shipped documenter,
`agents/documenter.md`, with the project root, the artifact path, the direction
contract, `PRODUCT.md`, `document.md`, the write boundary, and that choice.

Verify the outcome. New worlds, a seeded world's first build, and approved
system changes require a token-bearing `DESIGN.md` and its sidecar, not prose
alone. Finish only when review and documentation are complete.

On a comp-led build, record the final review disposition before the final
response:

```bash
"$LETS_DESIGN_RUNNER" build-phase finish --disposition <ship|fix|rebuild|recapture>
```

A refused `ship` is an unfinished build.

## Invariants

- The brief wins. A pinned world overrides a category default.
- Refinement preserves. A redesign replaces.
- The roll is what keeps a run from converging on the category default. No
  substitute, no skip, except a whole pinned direction.
- Never copy the direction contract into source or a delivered artifact.
- A crop of the comp is a reference, never a shipping pixel.
- Never write page code before the plates gate passes.
- The finish reviewer runs fresh, never inside the build thread.
- Unreviewed and undocumented is unfinished.

## Evidence

The comp-led gates and the finish detector are the evidence. When no runner
implements a verb, the matching check files stand in:

| Gate or pass | Check files |
|---|---|
| Organic clip and buried raster | `../checks/check-organic-clip-path.md`, `../checks/check-buried-raster.md` |
| Hero gate reads | `../checks/check-clipped-overflow-container.md`, `../checks/check-broken-image.md` |
| Finish detect pass | Every file in `../checks/`, grouped in `../checks/index.md` |
| Design system drift | `../checks/check-design-system-font.md`, `../checks/check-design-system-color.md`, `../checks/check-design-system-radius.md`, `../checks/check-design-system-font-size.md` |

The comp-diff, font-match, and build-phase verbs have no single check
substitute. They need the runner or the image methods in `../images/comp.md`
and `../images/fonts.md`.

## Report shape

Report the verdict at its actual scope, in the reviewer's own disposition word.
Name the phases closed, the phases still open, the disposition, and whether
`DESIGN.md` and the sidecar exist. A table with open material findings is never
announced as a pass.

## Attribution

Extracted and adapted from Impeccable,
https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul Bakaus.
Source: `skill/reference/new-work.md`.
