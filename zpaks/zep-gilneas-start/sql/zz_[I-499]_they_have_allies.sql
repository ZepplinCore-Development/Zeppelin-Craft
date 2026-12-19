-- ACI-535 / ACI-499 - 24681 They Have Allies, But So Do We: Wolfmaw Outriders 37938 ride wolves.
--
-- Retail Wolfmaw Outriders are orcs on a Riding War Wolf (warcraft.wiki.gg), and the template
-- already carries type_flags 0x800 ALLOW_MOUNTED_COMBAT, but both donors (Neltharion and
-- TDB 4.3.4) lost the mount: creature_template_addon.mount = 0 and no spawn addons. So the
-- outriders stood among the Orc Raiders as identical orcs on foot and players never told them
-- apart ("I did not see the outriders", 2026-12-19). Mount = stock 14334 (armoured black war
-- wolf, frostwolfhowler.m2; the Conquest Hold Outriders' mount). None of the 44 spawns has a
-- creature_addon row, so the template addon is what they load (needs a worldserver restart).

UPDATE creature_template_addon SET mount = 14334 WHERE entry = 37938;
