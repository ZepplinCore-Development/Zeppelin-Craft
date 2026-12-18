-- [I-567] mod-worgoblin SoundEntries: file names whose extension does not ship.
-- 3.3.5a opens SoundEntries files by their exact name (no .wav/.ogg fallback), so these
-- rows played nothing (hobgoblin creature VO, the 10th player flirt/silly line, FX_Laughing).
-- Found by: zep world zone-audio --all-sounds. One UPDATE per stock-imported id.

-- 18063 Hobgoblin_Aggro
UPDATE soundentries SET
  file_1 = 'hobgoblin_aggro_01.ogg',
  file_2 = 'hobgoblin_aggro_02.ogg',
  file_3 = 'hobgoblin_aggro_03.ogg',
  file_4 = 'hobgoblin_aggro_04.ogg',
  file_5 = 'hobgoblin_aggro_05.ogg',
  file_6 = 'hobgoblin_aggro_06.ogg',
  file_7 = 'hobgoblin_aggro_07.ogg',
  file_8 = 'hobgoblin_aggro_08.ogg',
  file_9 = 'hobgoblin_aggro_09.ogg',
  file_10 = 'hobgoblin_aggro_10.ogg'
WHERE id = 18063;

-- 18064 Hobgoblin_Attack
UPDATE soundentries SET
  file_1 = 'hobgoblin_attack_01.ogg',
  file_2 = 'hobgoblin_attack_02.ogg',
  file_3 = 'hobgoblin_attack_03.ogg',
  file_4 = 'hobgoblin_attack_04.ogg',
  file_5 = 'hobgoblin_attack_05.ogg',
  file_6 = 'hobgoblin_attack_06.ogg',
  file_7 = 'hobgoblin_attack_07.ogg',
  file_8 = 'hobgoblin_attack_08.ogg',
  file_9 = 'hobgoblin_attack_09.ogg',
  file_10 = 'hobgoblin_attack_10.ogg'
WHERE id = 18064;

-- 18065 Hobgoblin_AttackCrit
UPDATE soundentries SET
  file_1 = 'hobgoblin_attackcrit_01.ogg',
  file_2 = 'hobgoblin_attackcrit_02.ogg',
  file_3 = 'hobgoblin_attackcrit_03.ogg',
  file_4 = 'hobgoblin_attackcrit_04.ogg',
  file_5 = 'hobgoblin_attackcrit_05.ogg',
  file_6 = 'hobgoblin_attackcrit_06.ogg',
  file_7 = 'hobgoblin_attackcrit_07.ogg'
WHERE id = 18065;

-- 18066 Hobgoblin_Death
UPDATE soundentries SET
  file_1 = 'hobgoblin_death_01.ogg',
  file_2 = 'hobgoblin_death_02.ogg',
  file_3 = 'hobgoblin_death_03.ogg',
  file_4 = 'hobgoblin_death_04.ogg',
  file_5 = 'hobgoblin_death_05.ogg'
WHERE id = 18066;

-- 18067 Hobgoblin_PreAggro
UPDATE soundentries SET
  file_1 = 'hobgoblin_preaggro_01.ogg',
  file_2 = 'hobgoblin_preaggro_02.ogg',
  file_3 = 'hobgoblin_preaggro_03.ogg',
  file_4 = 'hobgoblin_preaggro_04.ogg',
  file_5 = 'hobgoblin_preaggro_05.ogg',
  file_6 = 'hobgoblin_preaggro_06.ogg'
WHERE id = 18067;

-- 18068 Hobgoblin_Wound
UPDATE soundentries SET
  file_1 = 'hobgoblin_wound_01.ogg',
  file_2 = 'hobgoblin_wound_02.ogg',
  file_3 = 'hobgoblin_wound_03.ogg',
  file_4 = 'hobgoblin_wound_04.ogg',
  file_5 = 'hobgoblin_wound_05.ogg',
  file_6 = 'hobgoblin_wound_06.ogg',
  file_7 = 'hobgoblin_wound_07.ogg',
  file_8 = 'hobgoblin_wound_08.ogg',
  file_9 = 'hobgoblin_wound_09.ogg'
WHERE id = 18068;

-- 18069 Hobgoblin_WoundCrit
UPDATE soundentries SET
  file_1 = 'hobgoblin_woundcrit_01.ogg',
  file_2 = 'hobgoblin_woundcrit_02.ogg',
  file_3 = 'hobgoblin_woundcrit_03.ogg',
  file_4 = 'hobgoblin_woundcrit_04.ogg'
WHERE id = 18069;

-- 18759 VO_PCGilneanFemale_Flirt
UPDATE soundentries SET
  file_10 = 'vo_pcgilneanfemale_flirt10.ogg'
WHERE id = 18759;

-- 19013 VO_PCGilneanMale_Flirt
UPDATE soundentries SET
  file_10 = 'vo_pcgilneanmale_flirt10.ogg'
WHERE id = 19013;

-- 19028 VO_PCGilneanMale_Silly
UPDATE soundentries SET
  file_10 = 'vo_pcgilneanmale_silly10.ogg'
WHERE id = 19028;

-- 19131 VO_PCGoblinMale_Flirt
UPDATE soundentries SET
  file_10 = 'vo_pcgoblinmale_flirt10.ogg'
WHERE id = 19131;

-- 19145 VO_PCGoblinMale_Silly
UPDATE soundentries SET
  file_10 = 'vo_pcgoblinmale_silly10.ogg'
WHERE id = 19145;

-- 19240 VO_PCGoblinFemale_Flirt
UPDATE soundentries SET
  file_10 = 'vo_pcgoblinfemale_flirt10.ogg'
WHERE id = 19240;

-- 19255 VO_PCGoblinFemale_Silly
UPDATE soundentries SET
  file_10 = 'vo_pcgoblinfemale_silly10.ogg'
WHERE id = 19255;

-- 19338 VO_PCWorgenMale_Flirt
UPDATE soundentries SET
  file_10 = 'vo_pcworgenmale_flirt10.ogg'
WHERE id = 19338;

-- 19355 VO_PCWorgenMale_Silly
UPDATE soundentries SET
  file_10 = 'vo_pcworgenmale_silly10.ogg'
WHERE id = 19355;

-- 19441 VO_PCWorgenFemale_Silly
UPDATE soundentries SET
  file_10 = 'vo_pcworgenfemale_silly10.ogg'
WHERE id = 19441;

-- 25541 FX_Laughing
UPDATE soundentries SET
  file_1 = 'character\\dwarf\\dwarfmale\\dwarfmalelaugh01.wav',
  file_2 = 'character\\gnome\\gnomemalelaugh01.wav',
  file_3 = 'creature\\humanfemalekid\\humanfemalekidlaugh2.wav',
  file_4 = 'character\\human\\female\\humanfemalelaugh01.wav',
  file_5 = 'creature\\humanmalekid\\humanmalekidlaugh3.wav',
  file_6 = 'creature\\orcmalekid\\orcmalekidlaugh1.wav',
  file_7 = 'character\\troll\\trollfemalelaugh01.wav',
  file_8 = 'character\\scourge\\scourgemale\\undeadmalelaugh01.wav',
  file_10 = 'character\\pcgoblinmale\\vo_pcgoblinmale_laugh03.ogg'
WHERE id = 25541;
