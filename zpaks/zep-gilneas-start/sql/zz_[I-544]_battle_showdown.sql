-- [I-544] 24904 The Battle for Gilneas City - the showdown in Light's Dawn Cathedral square
--
-- Retail ending: Genn charges Sylvanas and they cross swords, she throws him back with a shadow
-- burst ("ENOUGH!"), draws her bow ("Let's see how brave Gilneas gets on without its stubborn
-- leader!") and aims at him. Prince Liam runs in from the side ("FATHER!!!"), jumps in front of
-- him and takes the poisoned arrow. Genn cries "LIAM!! NO!!!", Liam's last words, Sylvanas "Such
-- a waste ... We will meet again!" and leaves. Staging follows the 8.x version of the scene
-- (youtube e3uu-LTQaMs, 6:10-6:35).
--
-- Donor row 0 of Sylvanas 38469 put her on a horse 1 s after every spawn (ADD_AURA 63643 Forsaken
-- Warhorse, a mounted aura, so no addon mount shows it). It is deleted: she waits and fights on foot.
-- The donor only had an ambient loop: Sylvanas 38469 rows 1-4 (event 1, every 180 s: yell 0,
-- Banshee Queen's Wail on the players in range, Shoot on Liam 38474, yell 1) and Liam 38474
-- rows 0-1 (yell 0 + die every 180 s) on a PHASE 1 spawn (13001157). In phase 1024 the player
-- saw her two yells with nobody to shoot, and nothing ever ended (Justin 2026-12-22).
--
-- Chain now (all players, with or without Prince Liam 38218's march, catapult drivers too):
--   Sylvanas 38469 id 11: every 2 s, any player (GM off) within 50 yd who still needs the credit
--   (condition: 24904 taken and not complete) -> data 0 1 on Genn 38470 ->
--   his charge + leap (zz_[I-499]_genn_jump.sql; he takes that data once per spawn, so repeats are
--   harmless) -> on landing Genn sets data 1 1 on Sylvanas -> her actionlist 3846900 below.
--   The condition stops the replay: phase 1024 stays until the turn-in, so without it the scene ran
--   again every ~74 s for a player who already had the credit (Justin 2026-12-27). The event has no
--   invoker; the core counts only players who meet the row's conditions (Zeppelin-Core, ACI-544).
--   Not a sight event (OOC_LOS / IC_LOS): vmaps block the view to her from much of the south, east
--   and north of the square. The first trigger was Lorna 38611's OOC_LOS, 26 yd to Sylvanas's
--   south-east: a player could stand in front of Sylvanas and nothing started.
--   Credit 38854 goes to every player within 80 yd at "Such a waste" (no effect on players
--   without 24904 in progress). It is the ONLY credit: Prince Liam's march (zz_[I-499]_battle_for_gilneas.sql)
--   no longer pays its own, or a marcher would arrive with the credit and never see the showdown. Then she despawns and respawns 30 s later.
--   The respawn is only for players who still need her. She is one shared spawn, so whoever just saw
--   her leave found her back 30 s later (Justin 2026-12-31). An object visibility condition hides her
--   from a player without 24904 in progress, except while she wears aura 62627, i.e. during a
--   scene: the credit comes 7.8 s before she leaves, and it must not cut her last line. So a player
--   with the credit sees her again only while a scene plays for somebody else. GM mode always sees her.
--
-- Staging: "ahead" = yards from Sylvanas along direction 2.7 rad, "side" = across it. Not her
--   spawn facing 2.443: Genn would stand on a navmesh seam there, and a knockback that starts on
--   one moves nobody (its raycast ends at once).
--   Genn lands at 3.2 ahead (2 s leap), then real melee swings both ways. Both are
--   aggressive only for the duel (a passive creature drops its victim every tick), with combat
--   movement off and 1000000 threat on each other, so nobody walks off or changes target.
--   The throw is Knockback 10689 (no damage class = no hit roll) with custom base points 133 =
--   13.3 yd/s up; with its 10 yd/s away that is 13.8 yd in 1.4 s, so Genn lands at 17. The shadow
--   nova is only a visual. A real spell can be resisted (Shadow Burst 28447 was, in its first
--   test). The donor's Banshee Queen's Wail 72113 is gone: it stuns everything within 150 yd for
--   30 s, the player and the militia included. A boss (type_flags 0x4) is never knocked back, so
--   the flag comes off Genn at the bottom of this file.
--   For the same reason she wears NPC Hit Buffs 62627: Shoot missed Liam once too.
--   Liam appears at 20 ahead / 20 to the side, runs to 13.5 / 7 and jumps to 12 / 0: between the
--   two, 5 yd before Genn. HIS list fires her arrow in mid-jump, so shot and jump cannot drift
--   apart. It hits as he lands (12 yd at speed 40 = 0.3 s).
--   Liam must stand more than 10 yd from her: Shoot 20463 has a 5 yd minimum range and the server
--   adds 5 yd of melee reach to it (Spell::CheckRange). Closer, the shot silently fails.
--   Liam takes Genn's faction 2173: his own 2163 is neutral to Sylvanas (16), and a creature may
--   only attack a hostile one, so the server refused her Shoot and no arrow ever flew.
-- Her acting: the client drops an emote on a unit that attacks (CGUnit_C::PlayEmoteAnimation), so
--   both stop fighting just before "ENOUGH!". (Heavy swing 54 / parry 441 emotes in the duel never
--   showed for that reason and are gone; the real swings are the fight.) Talk 1, exclamation 5 and
--   shout 22 also put any weapon away (AnimationData weapon flag 0x10), roar 15 does not: she roars
--   with swords in hand, gestures empty-handed, and only then draws the bow.
-- The rows are also kept out of the generator: smartai_exclude [0,38469,0..4] and
-- [0,38474,0..1], AI_NAME_PORTS 38474 (cli/commands/goblin_gen/creatures.py).
-- The spawn and template rows at the bottom load at boot only.

-- Donor ambient loop out; our DATA_SET row in.
DELETE FROM `smart_scripts` WHERE `entryorguid` = 38469 AND `source_type` = 0 AND `id` IN (0, 1, 2, 3, 4, 10, 11);
DELETE FROM `smart_scripts` WHERE `entryorguid` = 38474 AND `source_type` = 0;
DELETE FROM `smart_scripts` WHERE `entryorguid` IN (3846900, 3847001, 3847002, 3847400, 3847401) AND `source_type` = 9;
INSERT INTO `smart_scripts` (`entryorguid`, `source_type`, `id`, `link`, `event_type`, `event_phase_mask`, `event_chance`, `event_flags`, `event_param1`, `event_param2`, `event_param3`, `event_param4`, `event_param5`, `action_type`, `action_param1`, `action_param2`, `action_param3`, `action_param4`, `action_param5`, `action_param6`, `target_type`, `target_param1`, `target_param2`, `target_param3`, `target_param4`, `target_x`, `target_y`, `target_z`, `target_o`, `comment`) VALUES
  (38469, 0, 10, 0, 38, 0, 100, 0, 1, 1, 0, 0, 0, 80, 3846900, 2, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Lady Sylvanas Windrunner - Genn landed beside her (data 1 1) - showdown (I-544)'),
  (38469, 0, 11, 0, 101, 0, 100, 0, 1, 50, 2000, 2000, 2000, 45, 0, 1, 0, 0, 0, 0, 19, 38470, 150, 0, 0, 0, 0, 0, 0, 'Lady Sylvanas Windrunner - a player who still needs the credit (conditions 22/12) within 50 yd - King Genn Greymane charges (I-544)'),
  (3846900, 9, 0, 0, 0, 0, 100, 0, 0, 0, 0, 0, 0, 24, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Lady Sylvanas Windrunner - drops any fight and returns to her spot'),
  (3846900, 9, 1, 0, 0, 0, 100, 0, 0, 0, 0, 0, 0, 8, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Lady Sylvanas Windrunner - passive for the scene'),
  (3846900, 9, 2, 0, 0, 0, 100, 0, 0, 0, 0, 0, 0, 42, 0, 5, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Lady Sylvanas Windrunner - cannot be killed during the scene'),
  (3846900, 9, 3, 0, 0, 0, 100, 0, 0, 0, 0, 0, 0, 117, 1, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Lady Sylvanas Windrunner - no evade (a passive creature evades home when its combat ends)'),
  (3846900, 9, 4, 0, 0, 0, 100, 0, 0, 0, 0, 0, 0, 75, 62627, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Lady Sylvanas Windrunner - NPC Hit Buffs 62627 for the whole scene: her arrow cannot miss, and everyone sees her while she wears it (conditions 30/0/38469)'),
  (3846900, 9, 5, 0, 0, 0, 100, 0, 2200, 2200, 0, 0, 0, 45, 2, 1, 0, 0, 0, 0, 19, 38470, 100, 0, 0, 0, 0, 0, 0, 'Lady Sylvanas Windrunner - Genn has landed (the leap takes 2 s): his side of the sword fight (list 3847001)'),
  (3846900, 9, 6, 0, 0, 0, 100, 0, 0, 0, 0, 0, 0, 21, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Lady Sylvanas Windrunner - stands her ground: no combat movement'),
  (3846900, 9, 7, 0, 0, 0, 100, 0, 0, 0, 0, 0, 0, 8, 2, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Lady Sylvanas Windrunner - aggressive for the duel (a passive creature drops its victim every tick)'),
  (3846900, 9, 8, 0, 0, 0, 100, 0, 0, 0, 0, 0, 0, 49, 0, 0, 0, 0, 0, 0, 19, 38470, 100, 0, 0, 0, 0, 0, 0, 'Lady Sylvanas Windrunner - her side of the sword fight'),
  (3846900, 9, 9, 0, 0, 0, 100, 0, 0, 0, 0, 0, 0, 123, 1000000, 0, 0, 0, 0, 0, 19, 38470, 100, 0, 0, 0, 0, 0, 0, 'Lady Sylvanas Windrunner - nobody else can draw her off Genn'),
  (3846900, 9, 10, 0, 0, 0, 100, 0, 6700, 6700, 0, 0, 0, 8, 0, 0, 0, 0, 0, 0, 19, 38470, 100, 0, 0, 0, 0, 0, 0, 'Lady Sylvanas Windrunner - the fight stops (6.7 s of real swings): King Genn Greymane 38470 passive'),
  (3846900, 9, 11, 0, 0, 0, 100, 0, 0, 0, 0, 0, 0, 8, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Lady Sylvanas Windrunner - the fight stops: passive'),
  (3846900, 9, 12, 0, 0, 0, 100, 0, 0, 0, 0, 0, 0, 224, 0, 0, 0, 0, 0, 0, 19, 38470, 100, 0, 0, 0, 0, 0, 0, 'Lady Sylvanas Windrunner - King Genn Greymane 38470 lowers his sword'),
  (3846900, 9, 13, 0, 0, 0, 100, 0, 0, 0, 0, 0, 0, 224, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Lady Sylvanas Windrunner - lowers her swords, before the yell: the client plays no emote on a unit that attacks'),
  (3846900, 9, 14, 0, 0, 0, 100, 0, 200, 200, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Lady Sylvanas Windrunner - "ENOUGH!" (roars, creature_text emote 15)'),
  (3846900, 9, 15, 0, 0, 0, 100, 0, 1200, 1200, 0, 0, 0, 218, 10689, 2, 133, 0, 0, 0, 19, 38470, 100, 0, 0, 0, 0, 0, 0, 'Lady Sylvanas Windrunner - throws Genn back to 17 yd (Knockback 10689)'),
  (3846900, 9, 16, 0, 0, 0, 100, 0, 0, 0, 0, 0, 0, 229, 6803, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Lady Sylvanas Windrunner - shadow nova around her (SpellVisualKit 6803, the one of her wail)'),
  (3846900, 9, 17, 0, 0, 0, 100, 0, 0, 0, 0, 0, 0, 229, 2350, 0, 0, 0, 0, 0, 19, 38470, 100, 0, 0, 0, 0, 0, 0, 'Lady Sylvanas Windrunner - shadow burst on King Genn Greymane 38470 (SpellVisualKit 2350)'),
  (3846900, 9, 18, 0, 0, 0, 100, 0, 2100, 2100, 0, 0, 0, 27, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Lady Sylvanas Windrunner - out of combat, so the bow poses show'),
  (3846900, 9, 19, 0, 0, 0, 100, 0, 0, 0, 0, 0, 0, 66, 1, 0, 0, 0, 0, 0, 19, 38470, 100, 0, 0, 0, 0, 0, 0, 'Lady Sylvanas Windrunner - faces Genn'),
  (3846900, 9, 20, 0, 0, 0, 100, 0, 0, 0, 0, 0, 0, 1, 1, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Lady Sylvanas Windrunner - "Let''s see how brave Gilneas gets on without its stubborn leader!" (gestures 3 s with empty hands, creature_text emote 5)'),
  (3846900, 9, 21, 0, 0, 0, 100, 0, 3000, 3000, 0, 0, 0, 40, 2, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Lady Sylvanas Windrunner - draws her bow when the gesture ends (the talk animations put any weapon away)'),
  (3846900, 9, 22, 0, 0, 0, 100, 0, 0, 0, 0, 0, 0, 17, 384, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Lady Sylvanas Windrunner - arrow on the string, aims at Genn (STATE_HOLD_BOW)'),
  (3846900, 9, 23, 0, 0, 0, 100, 0, 700, 700, 0, 0, 0, 12, 38474, 3, 60000, 0, 0, 0, 8, 0, 0, 0, 0, -1687.59, 1638.44, 20.5, 4.73, 'Lady Sylvanas Windrunner - Prince Liam Greymane 38474 appears to the side; he runs the next part (lists 3847400 and 3847401)'),
  (3846900, 9, 24, 0, 0, 0, 100, 0, 18000, 18000, 0, 0, 0, 40, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Lady Sylvanas Windrunner - puts the bow away'),
  (3846900, 9, 25, 0, 0, 0, 100, 0, 0, 0, 0, 0, 0, 1, 2, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Lady Sylvanas Windrunner - "Such a waste ... We will meet again!" (talks 4 s, creature_text emote 1)'),
  (3846900, 9, 26, 0, 0, 0, 100, 0, 0, 0, 0, 0, 0, 33, 38854, 0, 0, 0, 0, 0, 18, 80, 0, 0, 0, 0, 0, 0, 0, 'Lady Sylvanas Windrunner - credit 38854 Battle for Gilneas City to the players in the square'),
  (3846900, 9, 27, 0, 0, 0, 100, 0, 4200, 4200, 0, 0, 0, 5, 5, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Lady Sylvanas Windrunner - a last gesture on "We will meet again!"'),
  (3846900, 9, 28, 0, 0, 0, 100, 0, 3600, 3600, 0, 0, 0, 41, 0, 30, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Lady Sylvanas Windrunner - leaves; back 30 s later for the next player'),
  (3847001, 9, 0, 0, 0, 0, 100, 0, 0, 0, 0, 0, 0, 101, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'King Genn Greymane - home is here now: his post is 90 yd away, and a creature that far from home may not attack'),
  (3847001, 9, 1, 0, 0, 0, 100, 0, 0, 0, 0, 0, 0, 42, 0, 5, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'King Genn Greymane - cannot be killed during the scene'),
  (3847001, 9, 2, 0, 0, 0, 100, 0, 0, 0, 0, 0, 0, 21, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'King Genn Greymane - no combat movement'),
  (3847001, 9, 3, 0, 0, 0, 100, 0, 0, 0, 0, 0, 0, 8, 2, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'King Genn Greymane - aggressive for the duel'),
  (3847001, 9, 4, 0, 0, 0, 100, 0, 0, 0, 0, 0, 0, 49, 0, 0, 0, 0, 0, 0, 19, 38469, 100, 0, 0, 0, 0, 0, 0, 'King Genn Greymane - fights Sylvanas'),
  (3847001, 9, 5, 0, 0, 0, 100, 0, 0, 0, 0, 0, 0, 123, 1000000, 0, 0, 0, 0, 0, 19, 38469, 100, 0, 0, 0, 0, 0, 0, 'King Genn Greymane - nobody else can draw him off Sylvanas'),
  (3847002, 9, 0, 0, 0, 0, 100, 0, 0, 0, 0, 0, 0, 69, 2, 0, 0, 0, 0, 0, 8, 0, 0, 0, 0, -1690.87, 1616.54, 20.5, 0, 'King Genn Greymane - runs to his fallen son'),
  (3847002, 9, 1, 0, 0, 0, 100, 0, 1200, 1200, 0, 0, 0, 66, 0, 0, 0, 0, 0, 0, 19, 38474, 100, 0, 0, 0, 0, 0, 0, 'King Genn Greymane - looks at him'),
  (3847002, 9, 2, 0, 0, 0, 100, 0, 300, 300, 0, 0, 0, 90, 8, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'King Genn Greymane - kneels beside him'),
  (3847400, 9, 0, 0, 0, 0, 100, 0, 0, 0, 0, 0, 0, 8, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Prince Liam Greymane - passive (no Forsaken nearby may pull him into a fight)'),
  (3847400, 9, 1, 0, 0, 0, 100, 0, 0, 0, 0, 0, 0, 42, 0, 5, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Prince Liam Greymane - cannot be killed before his last words'),
  (3847400, 9, 2, 0, 0, 0, 100, 0, 0, 0, 0, 0, 0, 59, 1, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Prince Liam Greymane - run'),
  (3847400, 9, 3, 0, 0, 0, 100, 0, 0, 0, 0, 0, 0, 117, 1, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Prince Liam Greymane - no evade (a passive creature evades home when its combat ends)'),
  (3847400, 9, 4, 0, 0, 0, 100, 0, 0, 0, 0, 0, 0, 2, 2173, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Prince Liam Greymane - Genn''s faction, hostile to Sylvanas: she could not shoot him before'),
  (3847400, 9, 5, 0, 0, 0, 100, 0, 600, 600, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Prince Liam Greymane - "FATHER!!!"'),
  (3847400, 9, 6, 0, 0, 0, 100, 0, 0, 0, 0, 0, 0, 69, 1, 0, 0, 0, 0, 0, 8, 0, 0, 0, 0, -1687.27, 1623.91, 20.5, 0, 'Prince Liam Greymane - runs in from the side (arrival: row id 1)'),
  (3847401, 9, 0, 0, 0, 0, 100, 0, 0, 0, 0, 0, 0, 97, 12, 6, 0, 0, 0, 0, 1, 0, 0, 0, 0, -1688.91, 1616.94, 20.5, 0, 'Prince Liam Greymane - jumps in front of his father (7 yd, 0.6 s)'),
  (3847401, 9, 1, 0, 0, 0, 100, 0, 300, 300, 0, 0, 0, 17, 0, 0, 0, 0, 0, 0, 19, 38469, 100, 0, 0, 0, 0, 0, 0, 'Prince Liam Greymane - Lady Sylvanas Windrunner 38469 lets go of the string'),
  (3847401, 9, 2, 0, 0, 0, 100, 0, 0, 0, 0, 0, 0, 86, 20463, 2, 19, 38469, 100, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Prince Liam Greymane - her arrow, meant for Genn, flies at Liam'),
  (3847401, 9, 3, 0, 0, 0, 100, 0, 300, 300, 0, 0, 0, 90, 7, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Prince Liam Greymane - hit as he lands: falls (stand state dead)'),
  (3847401, 9, 4, 0, 0, 0, 100, 0, 1200, 1200, 0, 0, 0, 1, 1, 0, 0, 0, 0, 0, 19, 38470, 100, 0, 0, 0, 0, 0, 0, 'Prince Liam Greymane - King Genn Greymane 38470 "LIAM!! NO!!!"'),
  (3847401, 9, 5, 0, 0, 0, 100, 0, 0, 0, 0, 0, 0, 45, 3, 1, 0, 0, 0, 0, 19, 38470, 100, 0, 0, 0, 0, 0, 0, 'Prince Liam Greymane - King Genn Greymane 38470 runs to him (list 3847002)'),
  (3847401, 9, 6, 0, 0, 0, 100, 0, 3000, 3000, 0, 0, 0, 1, 1, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Prince Liam Greymane - "We succeeded, father ..."'),
  (3847401, 9, 7, 0, 0, 0, 100, 0, 4000, 4000, 0, 0, 0, 1, 2, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Prince Liam Greymane - "We took back our city ... We have ..."'),
  (3847401, 9, 8, 0, 0, 0, 100, 0, 3000, 3000, 0, 0, 0, 37, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Prince Liam Greymane - dies'),
  (38474, 0, 2, 0, 54, 0, 100, 0, 0, 0, 0, 0, 0, 41, 0, 0, 0, 0, 0, 0, 9, 38218, 0, 110, 0, 0, 0, 0, 0, 'Prince Liam Greymane - a march Liam 38218 still within 110 yd is gone: one Liam in the square'),
  (38474, 0, 0, 0, 54, 0, 100, 0, 0, 0, 0, 0, 0, 80, 3847400, 2, 1, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Prince Liam Greymane - summoned by Sylvanas''s showdown - run in (I-544)'),
  (38474, 0, 1, 0, 34, 0, 100, 0, 8, 1, 0, 0, 0, 80, 3847401, 2, 1, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 'Prince Liam Greymane - arrived beside the line of fire - jump, arrow, last words (I-544)');

-- Her three lines (generated rows). Text of 0 and 2 = the exact words of the voice files 20457 / 20458
-- (transcribed; the donor text had "wasted" where she says "spent"). Line 1 has no retail voice.
-- Emotes (donor 0): roar, exclamation, talk.
UPDATE `creature_text` SET
  `Text` = CASE `GroupID`
    WHEN 0 THEN 'ENOUGH!'
    WHEN 2 THEN 'Such a waste! That arrow''s poison was not meant to be spent on your whelp! We will meet again!'
    ELSE `Text` END,
  `Emote` = CASE `GroupID` WHEN 0 THEN 15 WHEN 1 THEN 5 ELSE 1 END
WHERE `CreatureID` = 38469 AND `GroupID` IN (0, 1, 2);

-- Only a player with 24904 taken and not complete starts the scene (SourceGroup = row id 11 + 1).
DELETE FROM `conditions` WHERE `SourceTypeOrReferenceId` = 22 AND `SourceGroup` = 12 AND `SourceEntry` = 38469 AND `SourceId` = 0;
INSERT INTO `conditions` (`SourceTypeOrReferenceId`, `SourceGroup`, `SourceEntry`, `SourceId`, `ElseGroup`, `ConditionTypeOrReference`, `ConditionTarget`, `ConditionValue1`, `ConditionValue2`, `ConditionValue3`, `NegativeCondition`, `ErrorType`, `ErrorTextId`, `ScriptName`, `Comment`) VALUES
  (22, 12, 38469, 0, 0, 9, 0, 24904, 0, 0, 0, 0, 0, '', 'Lady Sylvanas Windrunner - showdown starts only for a player with 24904 in progress, not complete (I-544)');

-- Who sees her: a player with 24904 in progress (ElseGroup 0), or anybody during a scene (ElseGroup 1,
-- ConditionTarget 1 = Sylvanas herself wears 62627, effect 0). SourceGroup 0 = creature.
DELETE FROM `conditions` WHERE `SourceTypeOrReferenceId` = 30 AND `SourceGroup` = 0 AND `SourceEntry` = 38469 AND `SourceId` = 0;
INSERT INTO `conditions` (`SourceTypeOrReferenceId`, `SourceGroup`, `SourceEntry`, `SourceId`, `ElseGroup`, `ConditionTypeOrReference`, `ConditionTarget`, `ConditionValue1`, `ConditionValue2`, `ConditionValue3`, `NegativeCondition`, `ErrorType`, `ErrorTextId`, `ScriptName`, `Comment`) VALUES
  (30, 0, 38469, 0, 0, 9, 0, 24904, 0, 0, 0, 0, 0, '', 'Lady Sylvanas Windrunner - visible to a player with 24904 in progress, not complete (I-544)'),
  (30, 0, 38469, 0, 1, 1, 1, 62627, 0, 0, 0, 0, 0, '', 'Lady Sylvanas Windrunner - visible to everyone while her showdown plays: she wears 62627 (I-544)');

-- She fights on foot: no horse here either (mount 10721 on template and spawn, UNIT_FLAG_MOUNT 0x08000000 on
-- the spawn). Loaded at boot only.
UPDATE `creature_template_addon` SET `mount` = 0 WHERE `entry` = 38469;
UPDATE `creature_addon` SET `mount` = 0 WHERE `guid` = 13001152;
UPDATE `creature` SET `unit_flags` = 33088 WHERE `guid` = 13001152 AND `id` = 38469;

-- Genn without the boss flag (type_flags 0x4): EffectKnockBack skips a boss without a word.
UPDATE `creature_template` SET `type_flags` = 262144 WHERE `entry` = 38470;

-- The donor's phase-1 Liam who died on a loop in the square: gone (the showdown summons him).
DELETE FROM `creature` WHERE `guid` = 13001157 AND `id` = 38474;
DELETE FROM `creature_addon` WHERE `guid` = 13001157;

-- The three Soultethered Banshees 38473 round Sylvanas: gone. They had no script, no quest or
-- credit uses them, and they only stood there (Justin 2026-12-31).
DELETE FROM `creature` WHERE `guid` IN (13001154, 13001155, 13001156) AND `id` = 38473;
DELETE FROM `creature_addon` WHERE `guid` IN (13001154, 13001155, 13001156);
