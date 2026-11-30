# Seven Sages: craft skills

Systems design chat, Nov 30, 2026. **Status: DO NOT PULL. Draft for Joe; it goes in with tier 2.**
Data: `crafting_skills` in [`data/tier2.json`](data/tier2.json).

Joe: pottery cracking should be a **skill**, so the crack chance falls as the player gets better. This is a light system for that.
Lore fit: the Sage *knows* how pottery and fine knapping work; his hands still have to learn.

## How it works
- **Four craft skills**, each **level 0–5**. No menus, no points to spend: you get better by doing.
- **XP:** a successful craft gives **2 XP**, a failed one **1 XP** (you learn from mistakes too).
- **Levels at:** 6, 16, 32, 56, 90 XP. About 45 successful crafts to master a skill.
- **What a level does:** lowers the **failure chance** (table below) and makes that craft **6% faster per level** (30% faster at 5).
- **On failure** the inputs are lost (tools are never lost). Each skill's failure is listed below.
- **UI:** the recipe tooltip shows the skill and the chance ("Pottery 2: 18% crack chance"). A level-up shows a short message.

## The skills

| Skill | Covers | Failure | 0 | 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|---|---|---|
| **Pottery** | firing pots, bowls and jars | The piece cracks in the fire. It leaves 1 **potsherd**, which can replace grass as temper. | 35% | 26% | 18% | 11% | 6% | 3% |
| **Knapping** | every chert recipe | The chert breaks wrong and is lost. Simple flake tools (scraper, digger) are 10 points easier. | 30% | 22% | 15% | 10% | 6% | 3% |
| **Hide-working** | tanning hides and curing fur | The hide is ruined (hide and fat lost). | 20% | 14% | 9% | 6% | 3% | 1% |
| **Fire-making** | lighting with the hand drill | No flame: the 3 s is wasted but no charge is used. Try again. | 30% | 22% | 15% | 10% | 5% | 0% |

Why these four: they're the crafts where a real person fails often while learning, and each one already has a natural failure
(a cracked pot, a bad flake, a spoiled hide, a drill that won't catch). Plain assembly (cordage, lashing, sewing, placing camp pieces)
never fails.

**Fire-making** is the only tier 1 skill. It can come in with tier 2 so the first fire isn't frustrating while harvesting is still rough;
until then tier 1 lighting always works.

**Later candidates:** sewing (tier 2, if clothing needs more depth), smelting and smithing (tier 3–4: ruined castings), glassblowing (tier 4).
