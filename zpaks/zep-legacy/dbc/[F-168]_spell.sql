


-- =====================================================
-- SECTION 4: DURATION STANDARDISATION
-- =====================================================
-- Standardise all food/drink durations to 30 seconds.
--
-- NOTE: Food (aura 84 = MOD_REGEN) and Drink (aura 85 = MOD_POWER_REGEN)
-- are NOT periodic auras — the server regen system handles them every 2 seconds
-- in Player::RegenerateHealth() and Player::Regenerate() respectively.
-- The DBC amplitude field is IGNORED for food, and only controls the initial
-- delay for the PERIODIC_DUMMY (aura 226) drink mechanism.
-- Base points are treated as "per 5 seconds" by the engine (divided by 5000ms),
-- so they must NOT be modified — only duration is standardised here.

-- ---------------------------------------------------
-- 4a: Food health regen — standardise duration to 30s
-- ---------------------------------------------------
UPDATE `spell` SET `duration_index` = 9
WHERE `effect_apply_aura_name_1` = 84
AND `aura_interrupt_flags` = 262272
AND `id` NOT IN (40543);  -- exclude joke food "does nothing"

-- ---------------------------------------------------
-- 4b: Drink mana regen — standardise duration to 30s
-- ---------------------------------------------------
UPDATE `spell` SET `duration_index` = 9
WHERE `effect_apply_aura_name_2` IN (85, 226)
AND `aura_interrupt_flags` = 262272;

-- ---------------------------------------------------
-- 4c: Brain food / Brewfest drinks (effect 1) — standardise duration to 30s
-- ---------------------------------------------------
UPDATE `spell` SET `duration_index` = 9
WHERE `effect_apply_aura_name_1` = 85
AND `aura_interrupt_flags` = 262272;

-- ---------------------------------------------------
-- 4d: Hardcoded totals in the text (I-631)
-- ---------------------------------------------------
-- These stock descriptions multiply the per-5-sec amount by their OLD duration, so the
-- total was wrong once 4a-4c set 30 sec. 30 sec = ${$m/5*30}, as on the stock 30 sec drinks.
-- $m takes the cooking pot bonus on the x64 client. $o2 does not work on the standard
-- drinks: their mana sits on a dummy aura with a 2.2 sec period.
UPDATE `spell` SET `spell_desc_enus` = 'Restores ${$m2/5*30} mana over $d.  Must remain seated while drinking.'
WHERE `id` IN (430, 431, 432, 1133);

-- Brewfest drinks (mana in effect 1)
UPDATE `spell` SET `spell_desc_enus` = 'Restores ${$m1/5*30} mana over $d.  Must remain seated while drinking.  If you spend at least 10 seconds drinking you will become "well fed" and gain $44097s1 Stamina and Spirit for $44097d. Standard alcohol.' WHERE `id` = 44107;
UPDATE `spell` SET `spell_desc_enus` = 'Restores ${$m1/5*30} mana over $d.  Must remain seated while drinking.  If you spend at least 10 seconds drinking you will become "well fed" and gain $44098s1 Stamina and Spirit for $44098d. Standard alcohol.' WHERE `id` = 44109;
UPDATE `spell` SET `spell_desc_enus` = 'Restores ${$m1/5*30} mana over $d.  Must remain seated while drinking.  If you spend at least 10 seconds drinking you will become "well fed" and gain $44099s1 Stamina and Spirit for $44099d. Standard alcohol.' WHERE `id` = 44110;
UPDATE `spell` SET `spell_desc_enus` = 'Restores ${$m1/5*30} mana over $d.  Must remain seated while drinking.  If you spend at least 10 seconds drinking you will become "well fed" and gain $44100s1 Stamina and Spirit for $44100d. Standard alcohol.' WHERE `id` = 44111;

-- Fatty Bluefin: stock text counts 22.5 sec of a 30 sec food
UPDATE `spell` SET `spell_desc_enus` = 'Restores ${$m1/5*30} health over $d.  Can only be consumed underwater.  Must remain motionless while eating.'
WHERE `id` = 48720;

-- Black Jelly: its drink 64356 went from 60 to 30 sec
UPDATE `spell` SET `spell_desc_enus` = 'Restores $64355o1 health and ${$64356m1/5*30} mana over $64356d.  Must remain seated while eating.'
WHERE `id` = 64354;

-- ---------------------------------------------------
-- 4e: Drink cast by a food starts no drink cooldown (I-633)
-- ---------------------------------------------------
-- Clamlette Magnifique (food 64056) casts drink 72623 as a triggered spell, without an item. The client then
-- takes the cooldown from the DBC (category 59, 60 sec) instead of the item's 1 sec, and every drink in
-- the bags is locked for a minute. The server sets no cooldown for this cast.
UPDATE `spell` SET `category_recovery_time` = 0 WHERE `id` = 72623;

-- Slippery Eel (59227) casts food 43180 the same way and locked every food in the bags (category 11, 60 sec).
-- The items that use 43180 directly keep the 1 sec from item_template (I-639).
UPDATE `spell` SET `category_recovery_time` = 0 WHERE `id` = 43180;

-- [F-190] retire food/drink desc-var 186 (descs reverted to stock; addon owns the layer)
DELETE FROM `spelldescriptionvariables` WHERE `id` = 186;
