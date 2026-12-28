<img src="https://r2cdn.perplexity.ai/pplx-full-logo-primary-dark%402x.png" style="height:64px;margin-right:32px"/>

# JSON Structure Guidelines for Multi-System Miniature Database

## File Naming Convention

```
[Publisher]_[GameSystem]_[Faction]_[Edition].json
```

**Examples:**

- `GW_wh40k_tyranids_10th_edition.json`
- `GW_AoS_stormcast_eternals_4th_edition.json`
- `OPR_Battle_Brothers_3rd_edition.json`
- `CB_infinity_panoceania_n5_edition.json`


## Alignment System Framework

The alignment field organizes factions by ideological/factional grouping **within their game system context**:

### Warhammer 40,000 Alignments

Use these three alignments for all 40k-style sci-fi games:

```json
{
  "metadata": {
    "game_system": "Warhammer 40,000",
    "alignment": "Imperium",  // Human empire factions
    "alignment": "Chaos",     // Corrupted/daemon factions
    "alignment": "Xenos"      // Alien factions
  }
}
```

**Imperium Examples:**

- Space Marines, Astra Militarum, Adepta Sororitas, Imperial Knights, Adeptus Mechanicus

**Chaos Examples:**

- Chaos Space Marines, Death Guard, Thousand Sons, Chaos Daemons, Chaos Knights

**Xenos Examples:**

- Tyranids, Orks, Necrons, T'au, Aeldari, Drukhari


### Age of Sigmar / Fantasy Alignments

Use these four Grand Alliances for fantasy-style games:

```json
{
  "metadata": {
    "game_system": "Age of Sigmar",
    "alignment": "Order",       // Heroic/lawful factions
    "alignment": "Chaos",       // Corrupted/evil factions
    "alignment": "Death",       // Undead factions
    "alignment": "Destruction"  // Savage/anarchic factions
  }
}
```

**Order Examples:**

- Stormcast Eternals, Cities of Sigmar, Lumineth, Seraphon, Fyreslayers

**Chaos Examples:**

- Slaves to Darkness, Blades of Khorne, Disciples of Tzeentch, Skaven, Beasts of Chaos

**Death Examples:**

- Soulblight Gravelords, Nighthaunt, Ossiarch Bonereapers

**Destruction Examples:**

- Orruk Warclans, Gloomspite Gitz, Ogor Mawtribes, Sons of Behemat


### One Page Rules (Hybrid System)

OPR uses the **same core rules** for both sci-fi and fantasy, so armies from both settings can fight each other. Use the appropriate alignment based on the army's theme:

**Sci-Fi Armies (Grimdark Future):**

```json
{
  "metadata": {
    "game_system": "One Page Rules - Grimdark Future",
    "alignment": "Imperium"  // or "Chaos" or "Xenos"
  },
  "factions": [{
    "faction_name": "Battle Brothers",
    "gw_equivalent": "Space Marines"
  }]
}
```

**Fantasy Armies (Age of Fantasy):**

```json
{
  "metadata": {
    "game_system": "One Page Rules - Age of Fantasy", 
    "alignment": "Order"  // or "Chaos", "Death", "Destruction"
  },
  "factions": [{
    "faction_name": "Saurian Ancients",
    "gw_equivalent": "Seraphon/Lizardmen"
  }]
}
```


## Complete JSON Template Structure

```json
{
  "schema_version": "1.0",
  "metadata": {
    "game_system": "[System Name]",
    "alignment": "[Alignment Category]",
    "edition": "[Edition Number]",
    "last_updated": "YYYY-MM-DD",
    "author": "Community",
    "description": "[Brief faction description]"
  },
  "factions": [{
    "faction_name": "[Official Faction Name]",
    "faction_display_name": "[Display Name]",
    "sub_faction": "[Parent Faction if applicable, else null]",
    "general_paint_scheme": "[Common paint schemes and colors]",
    "core_rule": "[Unique faction mechanic]",
    "gw_equivalent": "[Optional: GW equivalent for non-GW games]",
    "models": [
      {
        "name": "[Model/Unit Name]",
        "category": "Characters|Infantry|Vehicles|Monsters|Fortifications",
        "description": "[Brief description, special rules, point cost if relevant]"
      }
    ]
  }]
}
```


## How It All Cobbles Together

Your import system creates a hierarchical organization:

```
📂 GAME SYSTEM LEVEL
  └─ Game is identified by metadata.game_system
  
  📂 ALIGNMENT LEVEL  
    └─ Factions grouped by metadata.alignment
    
    📂 FACTION LEVEL
      └─ Individual army from factions[0].faction_name
      
      📄 MODEL LEVEL
        └─ Individual miniatures from models[] array
```

**Visual Import Screen Structure:**

```
🎮 Warhammer 40,000
  ├─ 📂 Imperium (8 factions, 400+ models)
  │   ├─ Space Marines (Generic)
  │   ├─ Grey Knights  
  │   ├─ Astra Militarum
  │   ├─ Adepta Sororitas
  │   └─ ...
  ├─ 📂 Chaos (5 factions, 180+ models)
  │   ├─ Chaos Space Marines
  │   ├─ Emperor's Children
  │   ├─ Death Guard
  │   └─ ...
  └─ 📂 Xenos (8 factions, 320+ models)
      ├─ Tyranids
      ├─ Necrons
      └─ ...

🎮 Age of Sigmar
  ├─ 📂 Order (factions)
  ├─ 📂 Chaos (factions)
  ├─ 📂 Death (factions)
  └─ 📂 Destruction (factions)

🎮 One Page Rules
  ├─ 📂 Imperium (Battle Brothers, Human Defense Force...)
  ├─ 📂 Chaos (Havoc Brothers, Ratmen Clans...)
  ├─ 📂 Xenos (Robot Legions, Alien Hives...)
  ├─ 📂 Order (Saurian Ancients, High Elf Fleets...)
  ├─ 📂 Death (Undead Legions...)
  └─ 📂 Destruction (Orc Marauders...)
```


## Adding New Game Systems

### Example: Infinity by Corvus Belli

Infinity uses factions divided into major powers:

```json
{
  "schema_version": "1.0",
  "metadata": {
    "game_system": "Infinity",
    "alignment": "PanOceania",  // Use faction bloc names
    "edition": "N5",
    "last_updated": "2025-10-22"
  },
  "factions": [{
    "faction_name": "PanOceania",
    "models": [...]
  }]
}
```

**Infinity Alignment Options:**

- `"alignment": "PanOceania"` (Western powers)
- `"alignment": "Yu Jing"` (Eastern powers)
- `"alignment": "Ariadna"` (Colonial powers)
- `"alignment": "Haqqislam"` (Islamic powers)
- `"alignment": "Nomads"` (Independent ships)
- `"alignment": "Combined Army"` (Alien invaders)
- `"alignment": "ALEPH"` (AI faction)
- `"alignment": "Tohaa"` (Alien refugees)


### Example: Marvel Crisis Protocol

```json
{
  "metadata": {
    "game_system": "Marvel Crisis Protocol",
    "alignment": "Heroes",  // or "Villains" or "Neutral"
    "edition": "Current"
  }
}
```


### Example: Star Wars Legion

```json
{
  "metadata": {
    "game_system": "Star Wars Legion",
    "alignment": "Galactic Republic",  
    // or "Separatist Alliance", "Galactic Empire", "Rebel Alliance"
    "edition": "Current"
  }
}
```


## Key Principles

1. **Game System determines top-level grouping** - Files with same `game_system` appear together
2. **Alignment determines sub-grouping** - Similar factions cluster together
3. **Alignment vocabulary should match the game's lore** - Use "Imperium/Chaos/Xenos" for 40k-style, "Order/Chaos/Death/Destruction" for fantasy, faction bloc names for other games
4. **Consistency within a system** - All 40k factions use the same 3 alignments, all AoS use the same 4, etc.
5. **Optional GW equivalent field** - Helps users understand parallel armies in different systems

## Edge Cases \& Solutions

**Multi-Alignment Factions:**

- Genestealer Cults: Use `"alignment": "Xenos"` (they're alien hybrids, even if they serve Tyranids)
- Chaos Knights: Use `"alignment": "Chaos"` (corrupted, not Xenos)

**Neutral/Mercenary Factions:**

- Create an "Unaligned" or "Mercenary" alignment if the game system supports it
- Otherwise, assign to closest thematic match

**Cross-System Compatibility (like OPR):**

- Use the alignment that matches the army's THEME, not mixing rules
- Sci-fi themed = use 40k alignments (Imperium/Chaos/Xenos)
- Fantasy themed = use AoS alignments (Order/Chaos/Death/Destruction)

This framework lets you add any miniature game system while maintaining consistent organization! 🎯

