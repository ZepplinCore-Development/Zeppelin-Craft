-- ============================================================
-- I-567  Gilneas zone music - OA intro rows drifted from Cata 4.3.4
-- ============================================================
-- OA's [BASE,F-036] rows for two Gilneas subzone intros point at a NEIGHBOUR's
-- sound entry (Crowley Orchard plays the Stagecoach intro, Rygna's Lair the
-- Tal'doren one), and two rows carry a neighbour's name. Cata 4.3.4
-- (Whitemane ZoneIntroMusicTable.dbc) values; SE 23084 / 23092 and their mp3s
-- already ship (OA SoundEntries + PATCH-M). One UPDATE per stock-owned row.

UPDATE `zoneintromusictable` SET `sound_id` = 23084 WHERE `id` = 815;
UPDATE `zoneintromusictable` SET `name` = 'Intro-HaywardFishery' WHERE `id` = 816;
UPDATE `zoneintromusictable` SET `name` = 'Intro-NorthernHeadlands' WHERE `id` = 818;
UPDATE `zoneintromusictable` SET `sound_id` = 23092 WHERE `id` = 819;
