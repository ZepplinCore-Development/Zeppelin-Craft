-- [F-030] mod-worgoblin: worgen male facial hair rows (CharSections race 12 gender 0 section 2, keyed by HAIR colour)
-- The base import points these rows at Character\Worgen\FacialLowerHair0N_0C.blp / FacialUpperHair..., files that
-- exist nowhere. They used to point at the keyed retail head-coat layers (Male\WorgenMaleHairLower|Upper00_0N.blp,
-- Scripts/Character Skins/worgen_male_hair_colour.py), which painted the whole head coat - skull, cheeks, chin - in the
-- hair colour (ACI-460: skin and hair colour not cleanly split). Now no texture, like the female rows: the head coat is
-- the face row's own fur (section 1, keyed by SKIN colour, a darker shade of the body fur), and hair colour shows only
-- on the type-6 mane / hair style / beard meshes. `zep model colour-split --race 12 --sex 0` renders the split.

UPDATE `charsections` SET `texture_1` = '', `texture_2` = '' WHERE `id` = 20076;
UPDATE `charsections` SET `texture_1` = '', `texture_2` = '' WHERE `id` = 20077;
UPDATE `charsections` SET `texture_1` = '', `texture_2` = '' WHERE `id` = 20078;
UPDATE `charsections` SET `texture_1` = '', `texture_2` = '' WHERE `id` = 20079;
UPDATE `charsections` SET `texture_1` = '', `texture_2` = '' WHERE `id` = 20080;
UPDATE `charsections` SET `texture_1` = '', `texture_2` = '' WHERE `id` = 20081;
UPDATE `charsections` SET `texture_1` = '', `texture_2` = '' WHERE `id` = 20082;
UPDATE `charsections` SET `texture_1` = '', `texture_2` = '' WHERE `id` = 20083;
UPDATE `charsections` SET `texture_1` = '', `texture_2` = '' WHERE `id` = 20084;
UPDATE `charsections` SET `texture_1` = '', `texture_2` = '' WHERE `id` = 20085;
UPDATE `charsections` SET `texture_1` = '', `texture_2` = '' WHERE `id` = 20086;
UPDATE `charsections` SET `texture_1` = '', `texture_2` = '' WHERE `id` = 20087;
UPDATE `charsections` SET `texture_1` = '', `texture_2` = '' WHERE `id` = 20088;
UPDATE `charsections` SET `texture_1` = '', `texture_2` = '' WHERE `id` = 20089;
UPDATE `charsections` SET `texture_1` = '', `texture_2` = '' WHERE `id` = 20090;
UPDATE `charsections` SET `texture_1` = '', `texture_2` = '' WHERE `id` = 20091;
UPDATE `charsections` SET `texture_1` = '', `texture_2` = '' WHERE `id` = 20092;
UPDATE `charsections` SET `texture_1` = '', `texture_2` = '' WHERE `id` = 20093;
UPDATE `charsections` SET `texture_1` = '', `texture_2` = '' WHERE `id` = 20094;
UPDATE `charsections` SET `texture_1` = '', `texture_2` = '' WHERE `id` = 20095;
UPDATE `charsections` SET `texture_1` = '', `texture_2` = '' WHERE `id` = 20096;
UPDATE `charsections` SET `texture_1` = '', `texture_2` = '' WHERE `id` = 20097;
UPDATE `charsections` SET `texture_1` = '', `texture_2` = '' WHERE `id` = 20098;
UPDATE `charsections` SET `texture_1` = '', `texture_2` = '' WHERE `id` = 20099;
UPDATE `charsections` SET `texture_1` = '', `texture_2` = '' WHERE `id` = 20100;
UPDATE `charsections` SET `texture_1` = '', `texture_2` = '' WHERE `id` = 20101;
UPDATE `charsections` SET `texture_1` = '', `texture_2` = '' WHERE `id` = 20102;
UPDATE `charsections` SET `texture_1` = '', `texture_2` = '' WHERE `id` = 20103;
UPDATE `charsections` SET `texture_1` = '', `texture_2` = '' WHERE `id` = 20104;
UPDATE `charsections` SET `texture_1` = '', `texture_2` = '' WHERE `id` = 20105;
UPDATE `charsections` SET `texture_1` = '', `texture_2` = '' WHERE `id` = 20106;
UPDATE `charsections` SET `texture_1` = '', `texture_2` = '' WHERE `id` = 20107;
UPDATE `charsections` SET `texture_1` = '', `texture_2` = '' WHERE `id` = 20108;
UPDATE `charsections` SET `texture_1` = '', `texture_2` = '' WHERE `id` = 20109;
UPDATE `charsections` SET `texture_1` = '', `texture_2` = '' WHERE `id` = 20110;
UPDATE `charsections` SET `texture_1` = '', `texture_2` = '' WHERE `id` = 20111;
UPDATE `charsections` SET `texture_1` = '', `texture_2` = '' WHERE `id` = 20112;
UPDATE `charsections` SET `texture_1` = '', `texture_2` = '' WHERE `id` = 20113;
UPDATE `charsections` SET `texture_1` = '', `texture_2` = '' WHERE `id` = 20114;
UPDATE `charsections` SET `texture_1` = '', `texture_2` = '' WHERE `id` = 20115;
UPDATE `charsections` SET `texture_1` = '', `texture_2` = '' WHERE `id` = 20116;
UPDATE `charsections` SET `texture_1` = '', `texture_2` = '' WHERE `id` = 20117;
UPDATE `charsections` SET `texture_1` = '', `texture_2` = '' WHERE `id` = 20118;
UPDATE `charsections` SET `texture_1` = '', `texture_2` = '' WHERE `id` = 20119;
UPDATE `charsections` SET `texture_1` = '', `texture_2` = '' WHERE `id` = 20120;

-- [F-030] worgen Hair Color mane (CharSections hair rows, race 12, section 3, both sexes)
-- texture_1 = the M2's hair texture (type 6, ReplaceHairTexture). Both worgen M2s had no type-6 texture until the
-- mod-worgoblin model_transforms.json recipe added one and moved the mane / hair style / beard fur batches onto it.
-- Every style of a hair colour uses that colour's mane, from Scripts/Character Skins/worgen_mane_colour.py (the
-- colour-0 _Extra atlas's fur moved to the male face fur of the same hair colour). The base import pointed colour 0
-- at Character\Worgen\Hair00_00.blp (Blizzard's human-form hair layout, not this model's) and left 1-4 empty.

-- ACI-460 (2026-12-21): texture_2 / texture_3 = the scalp layer (lower / upper face box, keyed by hair colour, pasted
-- last on the head): the hair-colour coat cut to the cheek ruff and the crown (worgen_male_hair_colour.py SCALP_REGIONS).
-- ACI-460 (2027-01-02): the female rows carry one too (worgen_female_hair_colour.py): mane colour fading into the face.
UPDATE `charsections` SET `texture_1` = 'Character\\Worgen\\Male\\WorgenMaleMane00_00.blp', `texture_2` = 'Character\\Worgen\\Male\\WorgenMaleScalpLower00_00.blp', `texture_3` = 'Character\\Worgen\\Male\\WorgenMaleScalpUpper00_00.blp' WHERE `id` = 20121;
UPDATE `charsections` SET `texture_1` = 'Character\\Worgen\\Male\\WorgenMaleMane00_01.blp', `texture_2` = 'Character\\Worgen\\Male\\WorgenMaleScalpLower00_01.blp', `texture_3` = 'Character\\Worgen\\Male\\WorgenMaleScalpUpper00_01.blp' WHERE `id` = 20122;
UPDATE `charsections` SET `texture_1` = 'Character\\Worgen\\Male\\WorgenMaleMane00_02.blp', `texture_2` = 'Character\\Worgen\\Male\\WorgenMaleScalpLower00_02.blp', `texture_3` = 'Character\\Worgen\\Male\\WorgenMaleScalpUpper00_02.blp' WHERE `id` = 20123;
UPDATE `charsections` SET `texture_1` = 'Character\\Worgen\\Male\\WorgenMaleMane00_03.blp', `texture_2` = 'Character\\Worgen\\Male\\WorgenMaleScalpLower00_03.blp', `texture_3` = 'Character\\Worgen\\Male\\WorgenMaleScalpUpper00_03.blp' WHERE `id` = 20124;
UPDATE `charsections` SET `texture_1` = 'Character\\Worgen\\Male\\WorgenMaleMane00_04.blp', `texture_2` = 'Character\\Worgen\\Male\\WorgenMaleScalpLower00_04.blp', `texture_3` = 'Character\\Worgen\\Male\\WorgenMaleScalpUpper00_04.blp' WHERE `id` = 20125;
UPDATE `charsections` SET `texture_1` = 'Character\\Worgen\\Male\\WorgenMaleMane00_00.blp', `texture_2` = 'Character\\Worgen\\Male\\WorgenMaleScalpLower00_00.blp', `texture_3` = 'Character\\Worgen\\Male\\WorgenMaleScalpUpper00_00.blp' WHERE `id` = 20126;
UPDATE `charsections` SET `texture_1` = 'Character\\Worgen\\Male\\WorgenMaleMane00_01.blp', `texture_2` = 'Character\\Worgen\\Male\\WorgenMaleScalpLower00_01.blp', `texture_3` = 'Character\\Worgen\\Male\\WorgenMaleScalpUpper00_01.blp' WHERE `id` = 20127;
UPDATE `charsections` SET `texture_1` = 'Character\\Worgen\\Male\\WorgenMaleMane00_02.blp', `texture_2` = 'Character\\Worgen\\Male\\WorgenMaleScalpLower00_02.blp', `texture_3` = 'Character\\Worgen\\Male\\WorgenMaleScalpUpper00_02.blp' WHERE `id` = 20128;
UPDATE `charsections` SET `texture_1` = 'Character\\Worgen\\Male\\WorgenMaleMane00_03.blp', `texture_2` = 'Character\\Worgen\\Male\\WorgenMaleScalpLower00_03.blp', `texture_3` = 'Character\\Worgen\\Male\\WorgenMaleScalpUpper00_03.blp' WHERE `id` = 20129;
UPDATE `charsections` SET `texture_1` = 'Character\\Worgen\\Male\\WorgenMaleMane00_04.blp', `texture_2` = 'Character\\Worgen\\Male\\WorgenMaleScalpLower00_04.blp', `texture_3` = 'Character\\Worgen\\Male\\WorgenMaleScalpUpper00_04.blp' WHERE `id` = 20130;
UPDATE `charsections` SET `texture_1` = 'Character\\Worgen\\Male\\WorgenMaleMane00_00.blp', `texture_2` = 'Character\\Worgen\\Male\\WorgenMaleScalpLower00_00.blp', `texture_3` = 'Character\\Worgen\\Male\\WorgenMaleScalpUpper00_00.blp' WHERE `id` = 20131;
UPDATE `charsections` SET `texture_1` = 'Character\\Worgen\\Male\\WorgenMaleMane00_01.blp', `texture_2` = 'Character\\Worgen\\Male\\WorgenMaleScalpLower00_01.blp', `texture_3` = 'Character\\Worgen\\Male\\WorgenMaleScalpUpper00_01.blp' WHERE `id` = 20132;
UPDATE `charsections` SET `texture_1` = 'Character\\Worgen\\Male\\WorgenMaleMane00_02.blp', `texture_2` = 'Character\\Worgen\\Male\\WorgenMaleScalpLower00_02.blp', `texture_3` = 'Character\\Worgen\\Male\\WorgenMaleScalpUpper00_02.blp' WHERE `id` = 20133;
UPDATE `charsections` SET `texture_1` = 'Character\\Worgen\\Male\\WorgenMaleMane00_03.blp', `texture_2` = 'Character\\Worgen\\Male\\WorgenMaleScalpLower00_03.blp', `texture_3` = 'Character\\Worgen\\Male\\WorgenMaleScalpUpper00_03.blp' WHERE `id` = 20134;
UPDATE `charsections` SET `texture_1` = 'Character\\Worgen\\Male\\WorgenMaleMane00_04.blp', `texture_2` = 'Character\\Worgen\\Male\\WorgenMaleScalpLower00_04.blp', `texture_3` = 'Character\\Worgen\\Male\\WorgenMaleScalpUpper00_04.blp' WHERE `id` = 20135;
UPDATE `charsections` SET `texture_1` = 'Character\\Worgen\\Male\\WorgenMaleMane00_00.blp', `texture_2` = 'Character\\Worgen\\Male\\WorgenMaleScalpLower00_00.blp', `texture_3` = 'Character\\Worgen\\Male\\WorgenMaleScalpUpper00_00.blp' WHERE `id` = 20136;
UPDATE `charsections` SET `texture_1` = 'Character\\Worgen\\Male\\WorgenMaleMane00_01.blp', `texture_2` = 'Character\\Worgen\\Male\\WorgenMaleScalpLower00_01.blp', `texture_3` = 'Character\\Worgen\\Male\\WorgenMaleScalpUpper00_01.blp' WHERE `id` = 20137;
UPDATE `charsections` SET `texture_1` = 'Character\\Worgen\\Male\\WorgenMaleMane00_02.blp', `texture_2` = 'Character\\Worgen\\Male\\WorgenMaleScalpLower00_02.blp', `texture_3` = 'Character\\Worgen\\Male\\WorgenMaleScalpUpper00_02.blp' WHERE `id` = 20138;
UPDATE `charsections` SET `texture_1` = 'Character\\Worgen\\Male\\WorgenMaleMane00_03.blp', `texture_2` = 'Character\\Worgen\\Male\\WorgenMaleScalpLower00_03.blp', `texture_3` = 'Character\\Worgen\\Male\\WorgenMaleScalpUpper00_03.blp' WHERE `id` = 20139;
UPDATE `charsections` SET `texture_1` = 'Character\\Worgen\\Male\\WorgenMaleMane00_04.blp', `texture_2` = 'Character\\Worgen\\Male\\WorgenMaleScalpLower00_04.blp', `texture_3` = 'Character\\Worgen\\Male\\WorgenMaleScalpUpper00_04.blp' WHERE `id` = 20140;
UPDATE `charsections` SET `texture_1` = 'Character\\Worgen\\Male\\WorgenMaleMane00_00.blp', `texture_2` = 'Character\\Worgen\\Male\\WorgenMaleScalpLower00_00.blp', `texture_3` = 'Character\\Worgen\\Male\\WorgenMaleScalpUpper00_00.blp' WHERE `id` = 20141;
UPDATE `charsections` SET `texture_1` = 'Character\\Worgen\\Male\\WorgenMaleMane00_01.blp', `texture_2` = 'Character\\Worgen\\Male\\WorgenMaleScalpLower00_01.blp', `texture_3` = 'Character\\Worgen\\Male\\WorgenMaleScalpUpper00_01.blp' WHERE `id` = 20142;
UPDATE `charsections` SET `texture_1` = 'Character\\Worgen\\Male\\WorgenMaleMane00_02.blp', `texture_2` = 'Character\\Worgen\\Male\\WorgenMaleScalpLower00_02.blp', `texture_3` = 'Character\\Worgen\\Male\\WorgenMaleScalpUpper00_02.blp' WHERE `id` = 20143;
UPDATE `charsections` SET `texture_1` = 'Character\\Worgen\\Male\\WorgenMaleMane00_03.blp', `texture_2` = 'Character\\Worgen\\Male\\WorgenMaleScalpLower00_03.blp', `texture_3` = 'Character\\Worgen\\Male\\WorgenMaleScalpUpper00_03.blp' WHERE `id` = 20144;
UPDATE `charsections` SET `texture_1` = 'Character\\Worgen\\Male\\WorgenMaleMane00_04.blp', `texture_2` = 'Character\\Worgen\\Male\\WorgenMaleScalpLower00_04.blp', `texture_3` = 'Character\\Worgen\\Male\\WorgenMaleScalpUpper00_04.blp' WHERE `id` = 20145;
UPDATE `charsections` SET `texture_1` = 'Character\\Worgen\\Male\\WorgenMaleMane00_00.blp', `texture_2` = 'Character\\Worgen\\Male\\WorgenMaleScalpLower00_00.blp', `texture_3` = 'Character\\Worgen\\Male\\WorgenMaleScalpUpper00_00.blp' WHERE `id` = 20146;
UPDATE `charsections` SET `texture_1` = 'Character\\Worgen\\Male\\WorgenMaleMane00_01.blp', `texture_2` = 'Character\\Worgen\\Male\\WorgenMaleScalpLower00_01.blp', `texture_3` = 'Character\\Worgen\\Male\\WorgenMaleScalpUpper00_01.blp' WHERE `id` = 20147;
UPDATE `charsections` SET `texture_1` = 'Character\\Worgen\\Male\\WorgenMaleMane00_02.blp', `texture_2` = 'Character\\Worgen\\Male\\WorgenMaleScalpLower00_02.blp', `texture_3` = 'Character\\Worgen\\Male\\WorgenMaleScalpUpper00_02.blp' WHERE `id` = 20148;
UPDATE `charsections` SET `texture_1` = 'Character\\Worgen\\Male\\WorgenMaleMane00_03.blp', `texture_2` = 'Character\\Worgen\\Male\\WorgenMaleScalpLower00_03.blp', `texture_3` = 'Character\\Worgen\\Male\\WorgenMaleScalpUpper00_03.blp' WHERE `id` = 20149;
UPDATE `charsections` SET `texture_1` = 'Character\\Worgen\\Male\\WorgenMaleMane00_04.blp', `texture_2` = 'Character\\Worgen\\Male\\WorgenMaleScalpLower00_04.blp', `texture_3` = 'Character\\Worgen\\Male\\WorgenMaleScalpUpper00_04.blp' WHERE `id` = 20150;
UPDATE `charsections` SET `texture_1` = 'Character\\Worgen\\Male\\WorgenMaleMane00_00.blp', `texture_2` = 'Character\\Worgen\\Male\\WorgenMaleScalpLower00_00.blp', `texture_3` = 'Character\\Worgen\\Male\\WorgenMaleScalpUpper00_00.blp' WHERE `id` = 20151;
UPDATE `charsections` SET `texture_1` = 'Character\\Worgen\\Male\\WorgenMaleMane00_01.blp', `texture_2` = 'Character\\Worgen\\Male\\WorgenMaleScalpLower00_01.blp', `texture_3` = 'Character\\Worgen\\Male\\WorgenMaleScalpUpper00_01.blp' WHERE `id` = 20152;
UPDATE `charsections` SET `texture_1` = 'Character\\Worgen\\Male\\WorgenMaleMane00_02.blp', `texture_2` = 'Character\\Worgen\\Male\\WorgenMaleScalpLower00_02.blp', `texture_3` = 'Character\\Worgen\\Male\\WorgenMaleScalpUpper00_02.blp' WHERE `id` = 20153;
UPDATE `charsections` SET `texture_1` = 'Character\\Worgen\\Male\\WorgenMaleMane00_03.blp', `texture_2` = 'Character\\Worgen\\Male\\WorgenMaleScalpLower00_03.blp', `texture_3` = 'Character\\Worgen\\Male\\WorgenMaleScalpUpper00_03.blp' WHERE `id` = 20154;
UPDATE `charsections` SET `texture_1` = 'Character\\Worgen\\Male\\WorgenMaleMane00_04.blp', `texture_2` = 'Character\\Worgen\\Male\\WorgenMaleScalpLower00_04.blp', `texture_3` = 'Character\\Worgen\\Male\\WorgenMaleScalpUpper00_04.blp' WHERE `id` = 20155;
UPDATE `charsections` SET `texture_1` = 'Character\\Worgen\\Male\\WorgenMaleMane00_00.blp', `texture_2` = 'Character\\Worgen\\Male\\WorgenMaleScalpLower00_00.blp', `texture_3` = 'Character\\Worgen\\Male\\WorgenMaleScalpUpper00_00.blp' WHERE `id` = 20156;
UPDATE `charsections` SET `texture_1` = 'Character\\Worgen\\Male\\WorgenMaleMane00_01.blp', `texture_2` = 'Character\\Worgen\\Male\\WorgenMaleScalpLower00_01.blp', `texture_3` = 'Character\\Worgen\\Male\\WorgenMaleScalpUpper00_01.blp' WHERE `id` = 20157;
UPDATE `charsections` SET `texture_1` = 'Character\\Worgen\\Male\\WorgenMaleMane00_02.blp', `texture_2` = 'Character\\Worgen\\Male\\WorgenMaleScalpLower00_02.blp', `texture_3` = 'Character\\Worgen\\Male\\WorgenMaleScalpUpper00_02.blp' WHERE `id` = 20158;
UPDATE `charsections` SET `texture_1` = 'Character\\Worgen\\Male\\WorgenMaleMane00_03.blp', `texture_2` = 'Character\\Worgen\\Male\\WorgenMaleScalpLower00_03.blp', `texture_3` = 'Character\\Worgen\\Male\\WorgenMaleScalpUpper00_03.blp' WHERE `id` = 20159;
UPDATE `charsections` SET `texture_1` = 'Character\\Worgen\\Male\\WorgenMaleMane00_04.blp', `texture_2` = 'Character\\Worgen\\Male\\WorgenMaleScalpLower00_04.blp', `texture_3` = 'Character\\Worgen\\Male\\WorgenMaleScalpUpper00_04.blp' WHERE `id` = 20160;
UPDATE `charsections` SET `texture_1` = 'Character\\Worgen\\Male\\WorgenMaleMane00_00.blp', `texture_2` = 'Character\\Worgen\\Male\\WorgenMaleScalpLower00_00.blp', `texture_3` = 'Character\\Worgen\\Male\\WorgenMaleScalpUpper00_00.blp' WHERE `id` = 20161;
UPDATE `charsections` SET `texture_1` = 'Character\\Worgen\\Male\\WorgenMaleMane00_01.blp', `texture_2` = 'Character\\Worgen\\Male\\WorgenMaleScalpLower00_01.blp', `texture_3` = 'Character\\Worgen\\Male\\WorgenMaleScalpUpper00_01.blp' WHERE `id` = 20162;
UPDATE `charsections` SET `texture_1` = 'Character\\Worgen\\Male\\WorgenMaleMane00_02.blp', `texture_2` = 'Character\\Worgen\\Male\\WorgenMaleScalpLower00_02.blp', `texture_3` = 'Character\\Worgen\\Male\\WorgenMaleScalpUpper00_02.blp' WHERE `id` = 20163;
UPDATE `charsections` SET `texture_1` = 'Character\\Worgen\\Male\\WorgenMaleMane00_03.blp', `texture_2` = 'Character\\Worgen\\Male\\WorgenMaleScalpLower00_03.blp', `texture_3` = 'Character\\Worgen\\Male\\WorgenMaleScalpUpper00_03.blp' WHERE `id` = 20164;
UPDATE `charsections` SET `texture_1` = 'Character\\Worgen\\Male\\WorgenMaleMane00_04.blp', `texture_2` = 'Character\\Worgen\\Male\\WorgenMaleScalpLower00_04.blp', `texture_3` = 'Character\\Worgen\\Male\\WorgenMaleScalpUpper00_04.blp' WHERE `id` = 20165;
UPDATE `charsections` SET `texture_1` = 'Character\\Worgen\\Male\\WorgenMaleMane00_00.blp', `texture_2` = 'Character\\Worgen\\Male\\WorgenMaleScalpLower00_00.blp', `texture_3` = 'Character\\Worgen\\Male\\WorgenMaleScalpUpper00_00.blp' WHERE `id` = 20166;
UPDATE `charsections` SET `texture_1` = 'Character\\Worgen\\Male\\WorgenMaleMane00_01.blp', `texture_2` = 'Character\\Worgen\\Male\\WorgenMaleScalpLower00_01.blp', `texture_3` = 'Character\\Worgen\\Male\\WorgenMaleScalpUpper00_01.blp' WHERE `id` = 20167;
UPDATE `charsections` SET `texture_1` = 'Character\\Worgen\\Male\\WorgenMaleMane00_02.blp', `texture_2` = 'Character\\Worgen\\Male\\WorgenMaleScalpLower00_02.blp', `texture_3` = 'Character\\Worgen\\Male\\WorgenMaleScalpUpper00_02.blp' WHERE `id` = 20168;
UPDATE `charsections` SET `texture_1` = 'Character\\Worgen\\Male\\WorgenMaleMane00_03.blp', `texture_2` = 'Character\\Worgen\\Male\\WorgenMaleScalpLower00_03.blp', `texture_3` = 'Character\\Worgen\\Male\\WorgenMaleScalpUpper00_03.blp' WHERE `id` = 20169;
UPDATE `charsections` SET `texture_1` = 'Character\\Worgen\\Male\\WorgenMaleMane00_04.blp', `texture_2` = 'Character\\Worgen\\Male\\WorgenMaleScalpLower00_04.blp', `texture_3` = 'Character\\Worgen\\Male\\WorgenMaleScalpUpper00_04.blp' WHERE `id` = 20170;
UPDATE `charsections` SET `texture_1` = 'Character\\Worgen\\Male\\WorgenMaleMane00_00.blp', `texture_2` = 'Character\\Worgen\\Male\\WorgenMaleScalpLower00_00.blp', `texture_3` = 'Character\\Worgen\\Male\\WorgenMaleScalpUpper00_00.blp' WHERE `id` = 20171;
UPDATE `charsections` SET `texture_1` = 'Character\\Worgen\\Male\\WorgenMaleMane00_01.blp', `texture_2` = 'Character\\Worgen\\Male\\WorgenMaleScalpLower00_01.blp', `texture_3` = 'Character\\Worgen\\Male\\WorgenMaleScalpUpper00_01.blp' WHERE `id` = 20172;
UPDATE `charsections` SET `texture_1` = 'Character\\Worgen\\Male\\WorgenMaleMane00_02.blp', `texture_2` = 'Character\\Worgen\\Male\\WorgenMaleScalpLower00_02.blp', `texture_3` = 'Character\\Worgen\\Male\\WorgenMaleScalpUpper00_02.blp' WHERE `id` = 20173;
UPDATE `charsections` SET `texture_1` = 'Character\\Worgen\\Male\\WorgenMaleMane00_03.blp', `texture_2` = 'Character\\Worgen\\Male\\WorgenMaleScalpLower00_03.blp', `texture_3` = 'Character\\Worgen\\Male\\WorgenMaleScalpUpper00_03.blp' WHERE `id` = 20174;
UPDATE `charsections` SET `texture_1` = 'Character\\Worgen\\Male\\WorgenMaleMane00_04.blp', `texture_2` = 'Character\\Worgen\\Male\\WorgenMaleScalpLower00_04.blp', `texture_3` = 'Character\\Worgen\\Male\\WorgenMaleScalpUpper00_04.blp' WHERE `id` = 20175;
UPDATE `charsections` SET `texture_1` = 'Character\\Worgen\\Male\\WorgenMaleMane00_00.blp', `texture_2` = 'Character\\Worgen\\Male\\WorgenMaleScalpLower00_00.blp', `texture_3` = 'Character\\Worgen\\Male\\WorgenMaleScalpUpper00_00.blp' WHERE `id` = 20176;
UPDATE `charsections` SET `texture_1` = 'Character\\Worgen\\Male\\WorgenMaleMane00_01.blp', `texture_2` = 'Character\\Worgen\\Male\\WorgenMaleScalpLower00_01.blp', `texture_3` = 'Character\\Worgen\\Male\\WorgenMaleScalpUpper00_01.blp' WHERE `id` = 20177;
UPDATE `charsections` SET `texture_1` = 'Character\\Worgen\\Male\\WorgenMaleMane00_02.blp', `texture_2` = 'Character\\Worgen\\Male\\WorgenMaleScalpLower00_02.blp', `texture_3` = 'Character\\Worgen\\Male\\WorgenMaleScalpUpper00_02.blp' WHERE `id` = 20178;
UPDATE `charsections` SET `texture_1` = 'Character\\Worgen\\Male\\WorgenMaleMane00_03.blp', `texture_2` = 'Character\\Worgen\\Male\\WorgenMaleScalpLower00_03.blp', `texture_3` = 'Character\\Worgen\\Male\\WorgenMaleScalpUpper00_03.blp' WHERE `id` = 20179;
UPDATE `charsections` SET `texture_1` = 'Character\\Worgen\\Male\\WorgenMaleMane00_04.blp', `texture_2` = 'Character\\Worgen\\Male\\WorgenMaleScalpLower00_04.blp', `texture_3` = 'Character\\Worgen\\Male\\WorgenMaleScalpUpper00_04.blp' WHERE `id` = 20180;
UPDATE `charsections` SET `texture_1` = 'Character\\Worgen\\Male\\WorgenMaleMane00_00.blp', `texture_2` = 'Character\\Worgen\\Male\\WorgenMaleScalpLower00_00.blp', `texture_3` = 'Character\\Worgen\\Male\\WorgenMaleScalpUpper00_00.blp' WHERE `id` = 20181;
UPDATE `charsections` SET `texture_1` = 'Character\\Worgen\\Male\\WorgenMaleMane00_01.blp', `texture_2` = 'Character\\Worgen\\Male\\WorgenMaleScalpLower00_01.blp', `texture_3` = 'Character\\Worgen\\Male\\WorgenMaleScalpUpper00_01.blp' WHERE `id` = 20182;
UPDATE `charsections` SET `texture_1` = 'Character\\Worgen\\Male\\WorgenMaleMane00_02.blp', `texture_2` = 'Character\\Worgen\\Male\\WorgenMaleScalpLower00_02.blp', `texture_3` = 'Character\\Worgen\\Male\\WorgenMaleScalpUpper00_02.blp' WHERE `id` = 20183;
UPDATE `charsections` SET `texture_1` = 'Character\\Worgen\\Male\\WorgenMaleMane00_03.blp', `texture_2` = 'Character\\Worgen\\Male\\WorgenMaleScalpLower00_03.blp', `texture_3` = 'Character\\Worgen\\Male\\WorgenMaleScalpUpper00_03.blp' WHERE `id` = 20184;
UPDATE `charsections` SET `texture_1` = 'Character\\Worgen\\Male\\WorgenMaleMane00_04.blp', `texture_2` = 'Character\\Worgen\\Male\\WorgenMaleScalpLower00_04.blp', `texture_3` = 'Character\\Worgen\\Male\\WorgenMaleScalpUpper00_04.blp' WHERE `id` = 20185;
UPDATE `charsections` SET `texture_1` = 'Character\\Worgen\\Female\\WorgenFemaleMane00_00.blp', `texture_2` = 'Character\\Worgen\\Female\\WorgenFemaleScalpLower00_00.blp', `texture_3` = 'Character\\Worgen\\Female\\WorgenFemaleScalpUpper00_00.blp' WHERE `id` = 20527;
UPDATE `charsections` SET `texture_1` = 'Character\\Worgen\\Female\\WorgenFemaleMane00_01.blp', `texture_2` = 'Character\\Worgen\\Female\\WorgenFemaleScalpLower00_01.blp', `texture_3` = 'Character\\Worgen\\Female\\WorgenFemaleScalpUpper00_01.blp' WHERE `id` = 20528;
UPDATE `charsections` SET `texture_1` = 'Character\\Worgen\\Female\\WorgenFemaleMane00_02.blp', `texture_2` = 'Character\\Worgen\\Female\\WorgenFemaleScalpLower00_02.blp', `texture_3` = 'Character\\Worgen\\Female\\WorgenFemaleScalpUpper00_02.blp' WHERE `id` = 20529;
UPDATE `charsections` SET `texture_1` = 'Character\\Worgen\\Female\\WorgenFemaleMane00_03.blp', `texture_2` = 'Character\\Worgen\\Female\\WorgenFemaleScalpLower00_03.blp', `texture_3` = 'Character\\Worgen\\Female\\WorgenFemaleScalpUpper00_03.blp' WHERE `id` = 20530;
UPDATE `charsections` SET `texture_1` = 'Character\\Worgen\\Female\\WorgenFemaleMane00_04.blp', `texture_2` = 'Character\\Worgen\\Female\\WorgenFemaleScalpLower00_04.blp', `texture_3` = 'Character\\Worgen\\Female\\WorgenFemaleScalpUpper00_04.blp' WHERE `id` = 20531;
UPDATE `charsections` SET `texture_1` = 'Character\\Worgen\\Female\\WorgenFemaleMane00_00.blp', `texture_2` = 'Character\\Worgen\\Female\\WorgenFemaleScalpLower00_00.blp', `texture_3` = 'Character\\Worgen\\Female\\WorgenFemaleScalpUpper00_00.blp' WHERE `id` = 20532;
UPDATE `charsections` SET `texture_1` = 'Character\\Worgen\\Female\\WorgenFemaleMane00_01.blp', `texture_2` = 'Character\\Worgen\\Female\\WorgenFemaleScalpLower00_01.blp', `texture_3` = 'Character\\Worgen\\Female\\WorgenFemaleScalpUpper00_01.blp' WHERE `id` = 20533;
UPDATE `charsections` SET `texture_1` = 'Character\\Worgen\\Female\\WorgenFemaleMane00_02.blp', `texture_2` = 'Character\\Worgen\\Female\\WorgenFemaleScalpLower00_02.blp', `texture_3` = 'Character\\Worgen\\Female\\WorgenFemaleScalpUpper00_02.blp' WHERE `id` = 20534;
UPDATE `charsections` SET `texture_1` = 'Character\\Worgen\\Female\\WorgenFemaleMane00_03.blp', `texture_2` = 'Character\\Worgen\\Female\\WorgenFemaleScalpLower00_03.blp', `texture_3` = 'Character\\Worgen\\Female\\WorgenFemaleScalpUpper00_03.blp' WHERE `id` = 20535;
UPDATE `charsections` SET `texture_1` = 'Character\\Worgen\\Female\\WorgenFemaleMane00_04.blp', `texture_2` = 'Character\\Worgen\\Female\\WorgenFemaleScalpLower00_04.blp', `texture_3` = 'Character\\Worgen\\Female\\WorgenFemaleScalpUpper00_04.blp' WHERE `id` = 20536;
UPDATE `charsections` SET `texture_1` = 'Character\\Worgen\\Female\\WorgenFemaleMane00_00.blp', `texture_2` = 'Character\\Worgen\\Female\\WorgenFemaleScalpLower00_00.blp', `texture_3` = 'Character\\Worgen\\Female\\WorgenFemaleScalpUpper00_00.blp' WHERE `id` = 20537;
UPDATE `charsections` SET `texture_1` = 'Character\\Worgen\\Female\\WorgenFemaleMane00_01.blp', `texture_2` = 'Character\\Worgen\\Female\\WorgenFemaleScalpLower00_01.blp', `texture_3` = 'Character\\Worgen\\Female\\WorgenFemaleScalpUpper00_01.blp' WHERE `id` = 20538;
UPDATE `charsections` SET `texture_1` = 'Character\\Worgen\\Female\\WorgenFemaleMane00_02.blp', `texture_2` = 'Character\\Worgen\\Female\\WorgenFemaleScalpLower00_02.blp', `texture_3` = 'Character\\Worgen\\Female\\WorgenFemaleScalpUpper00_02.blp' WHERE `id` = 20539;
UPDATE `charsections` SET `texture_1` = 'Character\\Worgen\\Female\\WorgenFemaleMane00_03.blp', `texture_2` = 'Character\\Worgen\\Female\\WorgenFemaleScalpLower00_03.blp', `texture_3` = 'Character\\Worgen\\Female\\WorgenFemaleScalpUpper00_03.blp' WHERE `id` = 20540;
UPDATE `charsections` SET `texture_1` = 'Character\\Worgen\\Female\\WorgenFemaleMane00_04.blp', `texture_2` = 'Character\\Worgen\\Female\\WorgenFemaleScalpLower00_04.blp', `texture_3` = 'Character\\Worgen\\Female\\WorgenFemaleScalpUpper00_04.blp' WHERE `id` = 20541;
UPDATE `charsections` SET `texture_1` = 'Character\\Worgen\\Female\\WorgenFemaleMane00_00.blp', `texture_2` = 'Character\\Worgen\\Female\\WorgenFemaleScalpLower00_00.blp', `texture_3` = 'Character\\Worgen\\Female\\WorgenFemaleScalpUpper00_00.blp' WHERE `id` = 20542;
UPDATE `charsections` SET `texture_1` = 'Character\\Worgen\\Female\\WorgenFemaleMane00_01.blp', `texture_2` = 'Character\\Worgen\\Female\\WorgenFemaleScalpLower00_01.blp', `texture_3` = 'Character\\Worgen\\Female\\WorgenFemaleScalpUpper00_01.blp' WHERE `id` = 20543;
UPDATE `charsections` SET `texture_1` = 'Character\\Worgen\\Female\\WorgenFemaleMane00_02.blp', `texture_2` = 'Character\\Worgen\\Female\\WorgenFemaleScalpLower00_02.blp', `texture_3` = 'Character\\Worgen\\Female\\WorgenFemaleScalpUpper00_02.blp' WHERE `id` = 20544;
UPDATE `charsections` SET `texture_1` = 'Character\\Worgen\\Female\\WorgenFemaleMane00_03.blp', `texture_2` = 'Character\\Worgen\\Female\\WorgenFemaleScalpLower00_03.blp', `texture_3` = 'Character\\Worgen\\Female\\WorgenFemaleScalpUpper00_03.blp' WHERE `id` = 20545;
UPDATE `charsections` SET `texture_1` = 'Character\\Worgen\\Female\\WorgenFemaleMane00_04.blp', `texture_2` = 'Character\\Worgen\\Female\\WorgenFemaleScalpLower00_04.blp', `texture_3` = 'Character\\Worgen\\Female\\WorgenFemaleScalpUpper00_04.blp' WHERE `id` = 20546;
UPDATE `charsections` SET `texture_1` = 'Character\\Worgen\\Female\\WorgenFemaleMane00_00.blp', `texture_2` = 'Character\\Worgen\\Female\\WorgenFemaleScalpLower00_00.blp', `texture_3` = 'Character\\Worgen\\Female\\WorgenFemaleScalpUpper00_00.blp' WHERE `id` = 20547;
UPDATE `charsections` SET `texture_1` = 'Character\\Worgen\\Female\\WorgenFemaleMane00_01.blp', `texture_2` = 'Character\\Worgen\\Female\\WorgenFemaleScalpLower00_01.blp', `texture_3` = 'Character\\Worgen\\Female\\WorgenFemaleScalpUpper00_01.blp' WHERE `id` = 20548;
UPDATE `charsections` SET `texture_1` = 'Character\\Worgen\\Female\\WorgenFemaleMane00_02.blp', `texture_2` = 'Character\\Worgen\\Female\\WorgenFemaleScalpLower00_02.blp', `texture_3` = 'Character\\Worgen\\Female\\WorgenFemaleScalpUpper00_02.blp' WHERE `id` = 20549;
UPDATE `charsections` SET `texture_1` = 'Character\\Worgen\\Female\\WorgenFemaleMane00_03.blp', `texture_2` = 'Character\\Worgen\\Female\\WorgenFemaleScalpLower00_03.blp', `texture_3` = 'Character\\Worgen\\Female\\WorgenFemaleScalpUpper00_03.blp' WHERE `id` = 20550;
UPDATE `charsections` SET `texture_1` = 'Character\\Worgen\\Female\\WorgenFemaleMane00_04.blp', `texture_2` = 'Character\\Worgen\\Female\\WorgenFemaleScalpLower00_04.blp', `texture_3` = 'Character\\Worgen\\Female\\WorgenFemaleScalpUpper00_04.blp' WHERE `id` = 20551;
UPDATE `charsections` SET `texture_1` = 'Character\\Worgen\\Female\\WorgenFemaleMane00_00.blp', `texture_2` = 'Character\\Worgen\\Female\\WorgenFemaleScalpLower00_00.blp', `texture_3` = 'Character\\Worgen\\Female\\WorgenFemaleScalpUpper00_00.blp' WHERE `id` = 20552;
UPDATE `charsections` SET `texture_1` = 'Character\\Worgen\\Female\\WorgenFemaleMane00_01.blp', `texture_2` = 'Character\\Worgen\\Female\\WorgenFemaleScalpLower00_01.blp', `texture_3` = 'Character\\Worgen\\Female\\WorgenFemaleScalpUpper00_01.blp' WHERE `id` = 20553;
UPDATE `charsections` SET `texture_1` = 'Character\\Worgen\\Female\\WorgenFemaleMane00_02.blp', `texture_2` = 'Character\\Worgen\\Female\\WorgenFemaleScalpLower00_02.blp', `texture_3` = 'Character\\Worgen\\Female\\WorgenFemaleScalpUpper00_02.blp' WHERE `id` = 20554;
UPDATE `charsections` SET `texture_1` = 'Character\\Worgen\\Female\\WorgenFemaleMane00_03.blp', `texture_2` = 'Character\\Worgen\\Female\\WorgenFemaleScalpLower00_03.blp', `texture_3` = 'Character\\Worgen\\Female\\WorgenFemaleScalpUpper00_03.blp' WHERE `id` = 20555;
UPDATE `charsections` SET `texture_1` = 'Character\\Worgen\\Female\\WorgenFemaleMane00_04.blp', `texture_2` = 'Character\\Worgen\\Female\\WorgenFemaleScalpLower00_04.blp', `texture_3` = 'Character\\Worgen\\Female\\WorgenFemaleScalpUpper00_04.blp' WHERE `id` = 20556;
UPDATE `charsections` SET `texture_1` = 'Character\\Worgen\\Female\\WorgenFemaleMane00_00.blp', `texture_2` = 'Character\\Worgen\\Female\\WorgenFemaleScalpLower00_00.blp', `texture_3` = 'Character\\Worgen\\Female\\WorgenFemaleScalpUpper00_00.blp' WHERE `id` = 20557;
UPDATE `charsections` SET `texture_1` = 'Character\\Worgen\\Female\\WorgenFemaleMane00_01.blp', `texture_2` = 'Character\\Worgen\\Female\\WorgenFemaleScalpLower00_01.blp', `texture_3` = 'Character\\Worgen\\Female\\WorgenFemaleScalpUpper00_01.blp' WHERE `id` = 20558;
UPDATE `charsections` SET `texture_1` = 'Character\\Worgen\\Female\\WorgenFemaleMane00_02.blp', `texture_2` = 'Character\\Worgen\\Female\\WorgenFemaleScalpLower00_02.blp', `texture_3` = 'Character\\Worgen\\Female\\WorgenFemaleScalpUpper00_02.blp' WHERE `id` = 20559;
UPDATE `charsections` SET `texture_1` = 'Character\\Worgen\\Female\\WorgenFemaleMane00_03.blp', `texture_2` = 'Character\\Worgen\\Female\\WorgenFemaleScalpLower00_03.blp', `texture_3` = 'Character\\Worgen\\Female\\WorgenFemaleScalpUpper00_03.blp' WHERE `id` = 20560;
UPDATE `charsections` SET `texture_1` = 'Character\\Worgen\\Female\\WorgenFemaleMane00_04.blp', `texture_2` = 'Character\\Worgen\\Female\\WorgenFemaleScalpLower00_04.blp', `texture_3` = 'Character\\Worgen\\Female\\WorgenFemaleScalpUpper00_04.blp' WHERE `id` = 20561;
UPDATE `charsections` SET `texture_1` = 'Character\\Worgen\\Female\\WorgenFemaleMane00_00.blp', `texture_2` = 'Character\\Worgen\\Female\\WorgenFemaleScalpLower00_00.blp', `texture_3` = 'Character\\Worgen\\Female\\WorgenFemaleScalpUpper00_00.blp' WHERE `id` = 20562;
UPDATE `charsections` SET `texture_1` = 'Character\\Worgen\\Female\\WorgenFemaleMane00_01.blp', `texture_2` = 'Character\\Worgen\\Female\\WorgenFemaleScalpLower00_01.blp', `texture_3` = 'Character\\Worgen\\Female\\WorgenFemaleScalpUpper00_01.blp' WHERE `id` = 20563;
UPDATE `charsections` SET `texture_1` = 'Character\\Worgen\\Female\\WorgenFemaleMane00_02.blp', `texture_2` = 'Character\\Worgen\\Female\\WorgenFemaleScalpLower00_02.blp', `texture_3` = 'Character\\Worgen\\Female\\WorgenFemaleScalpUpper00_02.blp' WHERE `id` = 20564;
UPDATE `charsections` SET `texture_1` = 'Character\\Worgen\\Female\\WorgenFemaleMane00_03.blp', `texture_2` = 'Character\\Worgen\\Female\\WorgenFemaleScalpLower00_03.blp', `texture_3` = 'Character\\Worgen\\Female\\WorgenFemaleScalpUpper00_03.blp' WHERE `id` = 20565;
UPDATE `charsections` SET `texture_1` = 'Character\\Worgen\\Female\\WorgenFemaleMane00_04.blp', `texture_2` = 'Character\\Worgen\\Female\\WorgenFemaleScalpLower00_04.blp', `texture_3` = 'Character\\Worgen\\Female\\WorgenFemaleScalpUpper00_04.blp' WHERE `id` = 20566;
UPDATE `charsections` SET `texture_1` = 'Character\\Worgen\\Female\\WorgenFemaleMane00_00.blp', `texture_2` = 'Character\\Worgen\\Female\\WorgenFemaleScalpLower00_00.blp', `texture_3` = 'Character\\Worgen\\Female\\WorgenFemaleScalpUpper00_00.blp' WHERE `id` = 20567;
UPDATE `charsections` SET `texture_1` = 'Character\\Worgen\\Female\\WorgenFemaleMane00_01.blp', `texture_2` = 'Character\\Worgen\\Female\\WorgenFemaleScalpLower00_01.blp', `texture_3` = 'Character\\Worgen\\Female\\WorgenFemaleScalpUpper00_01.blp' WHERE `id` = 20568;
UPDATE `charsections` SET `texture_1` = 'Character\\Worgen\\Female\\WorgenFemaleMane00_02.blp', `texture_2` = 'Character\\Worgen\\Female\\WorgenFemaleScalpLower00_02.blp', `texture_3` = 'Character\\Worgen\\Female\\WorgenFemaleScalpUpper00_02.blp' WHERE `id` = 20569;
UPDATE `charsections` SET `texture_1` = 'Character\\Worgen\\Female\\WorgenFemaleMane00_03.blp', `texture_2` = 'Character\\Worgen\\Female\\WorgenFemaleScalpLower00_03.blp', `texture_3` = 'Character\\Worgen\\Female\\WorgenFemaleScalpUpper00_03.blp' WHERE `id` = 20570;
UPDATE `charsections` SET `texture_1` = 'Character\\Worgen\\Female\\WorgenFemaleMane00_04.blp', `texture_2` = 'Character\\Worgen\\Female\\WorgenFemaleScalpLower00_04.blp', `texture_3` = 'Character\\Worgen\\Female\\WorgenFemaleScalpUpper00_04.blp' WHERE `id` = 20571;
UPDATE `charsections` SET `texture_1` = 'Character\\Worgen\\Female\\WorgenFemaleMane00_00.blp', `texture_2` = 'Character\\Worgen\\Female\\WorgenFemaleScalpLower00_00.blp', `texture_3` = 'Character\\Worgen\\Female\\WorgenFemaleScalpUpper00_00.blp' WHERE `id` = 20572;
UPDATE `charsections` SET `texture_1` = 'Character\\Worgen\\Female\\WorgenFemaleMane00_01.blp', `texture_2` = 'Character\\Worgen\\Female\\WorgenFemaleScalpLower00_01.blp', `texture_3` = 'Character\\Worgen\\Female\\WorgenFemaleScalpUpper00_01.blp' WHERE `id` = 20573;
UPDATE `charsections` SET `texture_1` = 'Character\\Worgen\\Female\\WorgenFemaleMane00_02.blp', `texture_2` = 'Character\\Worgen\\Female\\WorgenFemaleScalpLower00_02.blp', `texture_3` = 'Character\\Worgen\\Female\\WorgenFemaleScalpUpper00_02.blp' WHERE `id` = 20574;
UPDATE `charsections` SET `texture_1` = 'Character\\Worgen\\Female\\WorgenFemaleMane00_03.blp', `texture_2` = 'Character\\Worgen\\Female\\WorgenFemaleScalpLower00_03.blp', `texture_3` = 'Character\\Worgen\\Female\\WorgenFemaleScalpUpper00_03.blp' WHERE `id` = 20575;
UPDATE `charsections` SET `texture_1` = 'Character\\Worgen\\Female\\WorgenFemaleMane00_04.blp', `texture_2` = 'Character\\Worgen\\Female\\WorgenFemaleScalpLower00_04.blp', `texture_3` = 'Character\\Worgen\\Female\\WorgenFemaleScalpUpper00_04.blp' WHERE `id` = 20576;
UPDATE `charsections` SET `texture_1` = 'Character\\Worgen\\Female\\WorgenFemaleMane00_00.blp', `texture_2` = 'Character\\Worgen\\Female\\WorgenFemaleScalpLower00_00.blp', `texture_3` = 'Character\\Worgen\\Female\\WorgenFemaleScalpUpper00_00.blp' WHERE `id` = 20577;
UPDATE `charsections` SET `texture_1` = 'Character\\Worgen\\Female\\WorgenFemaleMane00_01.blp', `texture_2` = 'Character\\Worgen\\Female\\WorgenFemaleScalpLower00_01.blp', `texture_3` = 'Character\\Worgen\\Female\\WorgenFemaleScalpUpper00_01.blp' WHERE `id` = 20578;
UPDATE `charsections` SET `texture_1` = 'Character\\Worgen\\Female\\WorgenFemaleMane00_02.blp', `texture_2` = 'Character\\Worgen\\Female\\WorgenFemaleScalpLower00_02.blp', `texture_3` = 'Character\\Worgen\\Female\\WorgenFemaleScalpUpper00_02.blp' WHERE `id` = 20579;
UPDATE `charsections` SET `texture_1` = 'Character\\Worgen\\Female\\WorgenFemaleMane00_03.blp', `texture_2` = 'Character\\Worgen\\Female\\WorgenFemaleScalpLower00_03.blp', `texture_3` = 'Character\\Worgen\\Female\\WorgenFemaleScalpUpper00_03.blp' WHERE `id` = 20580;
UPDATE `charsections` SET `texture_1` = 'Character\\Worgen\\Female\\WorgenFemaleMane00_04.blp', `texture_2` = 'Character\\Worgen\\Female\\WorgenFemaleScalpLower00_04.blp', `texture_3` = 'Character\\Worgen\\Female\\WorgenFemaleScalpUpper00_04.blp' WHERE `id` = 20581;
UPDATE `charsections` SET `texture_1` = 'Character\\Worgen\\Female\\WorgenFemaleMane00_00.blp', `texture_2` = 'Character\\Worgen\\Female\\WorgenFemaleScalpLower00_00.blp', `texture_3` = 'Character\\Worgen\\Female\\WorgenFemaleScalpUpper00_00.blp' WHERE `id` = 20582;
UPDATE `charsections` SET `texture_1` = 'Character\\Worgen\\Female\\WorgenFemaleMane00_01.blp', `texture_2` = 'Character\\Worgen\\Female\\WorgenFemaleScalpLower00_01.blp', `texture_3` = 'Character\\Worgen\\Female\\WorgenFemaleScalpUpper00_01.blp' WHERE `id` = 20583;
UPDATE `charsections` SET `texture_1` = 'Character\\Worgen\\Female\\WorgenFemaleMane00_02.blp', `texture_2` = 'Character\\Worgen\\Female\\WorgenFemaleScalpLower00_02.blp', `texture_3` = 'Character\\Worgen\\Female\\WorgenFemaleScalpUpper00_02.blp' WHERE `id` = 20584;
UPDATE `charsections` SET `texture_1` = 'Character\\Worgen\\Female\\WorgenFemaleMane00_03.blp', `texture_2` = 'Character\\Worgen\\Female\\WorgenFemaleScalpLower00_03.blp', `texture_3` = 'Character\\Worgen\\Female\\WorgenFemaleScalpUpper00_03.blp' WHERE `id` = 20585;
UPDATE `charsections` SET `texture_1` = 'Character\\Worgen\\Female\\WorgenFemaleMane00_04.blp', `texture_2` = 'Character\\Worgen\\Female\\WorgenFemaleScalpLower00_04.blp', `texture_3` = 'Character\\Worgen\\Female\\WorgenFemaleScalpUpper00_04.blp' WHERE `id` = 20586;
UPDATE `charsections` SET `texture_1` = 'Character\\Worgen\\Female\\WorgenFemaleMane00_00.blp', `texture_2` = 'Character\\Worgen\\Female\\WorgenFemaleScalpLower00_00.blp', `texture_3` = 'Character\\Worgen\\Female\\WorgenFemaleScalpUpper00_00.blp' WHERE `id` = 20587;
UPDATE `charsections` SET `texture_1` = 'Character\\Worgen\\Female\\WorgenFemaleMane00_01.blp', `texture_2` = 'Character\\Worgen\\Female\\WorgenFemaleScalpLower00_01.blp', `texture_3` = 'Character\\Worgen\\Female\\WorgenFemaleScalpUpper00_01.blp' WHERE `id` = 20588;
UPDATE `charsections` SET `texture_1` = 'Character\\Worgen\\Female\\WorgenFemaleMane00_02.blp', `texture_2` = 'Character\\Worgen\\Female\\WorgenFemaleScalpLower00_02.blp', `texture_3` = 'Character\\Worgen\\Female\\WorgenFemaleScalpUpper00_02.blp' WHERE `id` = 20589;
UPDATE `charsections` SET `texture_1` = 'Character\\Worgen\\Female\\WorgenFemaleMane00_03.blp', `texture_2` = 'Character\\Worgen\\Female\\WorgenFemaleScalpLower00_03.blp', `texture_3` = 'Character\\Worgen\\Female\\WorgenFemaleScalpUpper00_03.blp' WHERE `id` = 20590;
UPDATE `charsections` SET `texture_1` = 'Character\\Worgen\\Female\\WorgenFemaleMane00_04.blp', `texture_2` = 'Character\\Worgen\\Female\\WorgenFemaleScalpLower00_04.blp', `texture_3` = 'Character\\Worgen\\Female\\WorgenFemaleScalpUpper00_04.blp' WHERE `id` = 20591;
UPDATE `charsections` SET `texture_1` = 'Character\\Worgen\\Female\\WorgenFemaleMane00_00.blp', `texture_2` = 'Character\\Worgen\\Female\\WorgenFemaleScalpLower00_00.blp', `texture_3` = 'Character\\Worgen\\Female\\WorgenFemaleScalpUpper00_00.blp' WHERE `id` = 20592;
UPDATE `charsections` SET `texture_1` = 'Character\\Worgen\\Female\\WorgenFemaleMane00_01.blp', `texture_2` = 'Character\\Worgen\\Female\\WorgenFemaleScalpLower00_01.blp', `texture_3` = 'Character\\Worgen\\Female\\WorgenFemaleScalpUpper00_01.blp' WHERE `id` = 20593;
UPDATE `charsections` SET `texture_1` = 'Character\\Worgen\\Female\\WorgenFemaleMane00_02.blp', `texture_2` = 'Character\\Worgen\\Female\\WorgenFemaleScalpLower00_02.blp', `texture_3` = 'Character\\Worgen\\Female\\WorgenFemaleScalpUpper00_02.blp' WHERE `id` = 20594;
UPDATE `charsections` SET `texture_1` = 'Character\\Worgen\\Female\\WorgenFemaleMane00_03.blp', `texture_2` = 'Character\\Worgen\\Female\\WorgenFemaleScalpLower00_03.blp', `texture_3` = 'Character\\Worgen\\Female\\WorgenFemaleScalpUpper00_03.blp' WHERE `id` = 20595;
UPDATE `charsections` SET `texture_1` = 'Character\\Worgen\\Female\\WorgenFemaleMane00_04.blp', `texture_2` = 'Character\\Worgen\\Female\\WorgenFemaleScalpLower00_04.blp', `texture_3` = 'Character\\Worgen\\Female\\WorgenFemaleScalpUpper00_04.blp' WHERE `id` = 20596;
UPDATE `charsections` SET `texture_1` = 'Character\\Worgen\\Female\\WorgenFemaleMane00_00.blp', `texture_2` = 'Character\\Worgen\\Female\\WorgenFemaleScalpLower00_00.blp', `texture_3` = 'Character\\Worgen\\Female\\WorgenFemaleScalpUpper00_00.blp' WHERE `id` = 20597;
UPDATE `charsections` SET `texture_1` = 'Character\\Worgen\\Female\\WorgenFemaleMane00_01.blp', `texture_2` = 'Character\\Worgen\\Female\\WorgenFemaleScalpLower00_01.blp', `texture_3` = 'Character\\Worgen\\Female\\WorgenFemaleScalpUpper00_01.blp' WHERE `id` = 20598;
UPDATE `charsections` SET `texture_1` = 'Character\\Worgen\\Female\\WorgenFemaleMane00_02.blp', `texture_2` = 'Character\\Worgen\\Female\\WorgenFemaleScalpLower00_02.blp', `texture_3` = 'Character\\Worgen\\Female\\WorgenFemaleScalpUpper00_02.blp' WHERE `id` = 20599;
UPDATE `charsections` SET `texture_1` = 'Character\\Worgen\\Female\\WorgenFemaleMane00_03.blp', `texture_2` = 'Character\\Worgen\\Female\\WorgenFemaleScalpLower00_03.blp', `texture_3` = 'Character\\Worgen\\Female\\WorgenFemaleScalpUpper00_03.blp' WHERE `id` = 20600;
UPDATE `charsections` SET `texture_1` = 'Character\\Worgen\\Female\\WorgenFemaleMane00_04.blp', `texture_2` = 'Character\\Worgen\\Female\\WorgenFemaleScalpLower00_04.blp', `texture_3` = 'Character\\Worgen\\Female\\WorgenFemaleScalpUpper00_04.blp' WHERE `id` = 20601;

-- [F-030] worgen underwear (CharSections race 12, section 4), ACI-460: retail gives every skin colour its own underwear
-- texture, the cloth painted over that colour's own thigh / chest fur (WorgenMale|FemaleNaked*Skin00_NN, opaque). The base
-- import pointed every colour at WorgenMale|FemaleNaked*Skin_regular|_dk.blp, files retail does not have; the female pair's
-- alpha is cut wrong (cloth transparent, pale grey fur opaque), so every colour wore the same pale fur on its chest sides
-- and thighs (user report: torso and thighs one colour, arms and legs another). retail_worgoblin_colours.py recolours
-- these per colour for the extra colours 8+ / 12+.
UPDATE `charsections` SET `texture_1` = 'Character\\Worgen\\Male\\WorgenMaleNakedPelvisSkin00_00.blp' WHERE `id` = 20186;
UPDATE `charsections` SET `texture_1` = 'Character\\Worgen\\Male\\WorgenMaleNakedPelvisSkin00_01.blp' WHERE `id` = 20187;
UPDATE `charsections` SET `texture_1` = 'Character\\Worgen\\Male\\WorgenMaleNakedPelvisSkin00_02.blp' WHERE `id` = 20188;
UPDATE `charsections` SET `texture_1` = 'Character\\Worgen\\Male\\WorgenMaleNakedPelvisSkin00_03.blp' WHERE `id` = 20189;
UPDATE `charsections` SET `texture_1` = 'Character\\Worgen\\Male\\WorgenMaleNakedPelvisSkin00_04.blp' WHERE `id` = 20190;
UPDATE `charsections` SET `texture_1` = 'Character\\Worgen\\Male\\WorgenMaleNakedPelvisSkin00_05.blp' WHERE `id` = 20191;
UPDATE `charsections` SET `texture_1` = 'Character\\Worgen\\Male\\WorgenMaleNakedPelvisSkin00_06.blp' WHERE `id` = 20192;
UPDATE `charsections` SET `texture_1` = 'Character\\Worgen\\Male\\WorgenMaleNakedPelvisSkin00_07.blp' WHERE `id` = 20193;
UPDATE `charsections` SET `texture_1` = 'Character\\Worgen\\Female\\WorgenFemaleNakedPelvisSkin00_00.blp', `texture_2` = 'Character\\Worgen\\Female\\WorgenFemaleNakedTorsoSkin00_00.blp' WHERE `id` = 20602;
UPDATE `charsections` SET `texture_1` = 'Character\\Worgen\\Female\\WorgenFemaleNakedPelvisSkin00_01.blp', `texture_2` = 'Character\\Worgen\\Female\\WorgenFemaleNakedTorsoSkin00_01.blp' WHERE `id` = 20603;
UPDATE `charsections` SET `texture_1` = 'Character\\Worgen\\Female\\WorgenFemaleNakedPelvisSkin00_02.blp', `texture_2` = 'Character\\Worgen\\Female\\WorgenFemaleNakedTorsoSkin00_02.blp' WHERE `id` = 20604;
UPDATE `charsections` SET `texture_1` = 'Character\\Worgen\\Female\\WorgenFemaleNakedPelvisSkin00_03.blp', `texture_2` = 'Character\\Worgen\\Female\\WorgenFemaleNakedTorsoSkin00_03.blp' WHERE `id` = 20605;
UPDATE `charsections` SET `texture_1` = 'Character\\Worgen\\Female\\WorgenFemaleNakedPelvisSkin00_04.blp', `texture_2` = 'Character\\Worgen\\Female\\WorgenFemaleNakedTorsoSkin00_04.blp' WHERE `id` = 20606;
UPDATE `charsections` SET `texture_1` = 'Character\\Worgen\\Female\\WorgenFemaleNakedPelvisSkin00_05.blp', `texture_2` = 'Character\\Worgen\\Female\\WorgenFemaleNakedTorsoSkin00_05.blp' WHERE `id` = 20607;
UPDATE `charsections` SET `texture_1` = 'Character\\Worgen\\Female\\WorgenFemaleNakedPelvisSkin00_06.blp', `texture_2` = 'Character\\Worgen\\Female\\WorgenFemaleNakedTorsoSkin00_06.blp' WHERE `id` = 20608;
UPDATE `charsections` SET `texture_1` = 'Character\\Worgen\\Female\\WorgenFemaleNakedPelvisSkin00_07.blp', `texture_2` = 'Character\\Worgen\\Female\\WorgenFemaleNakedTorsoSkin00_07.blp' WHERE `id` = 20609;
UPDATE `charsections` SET `texture_1` = 'Character\\Worgen\\Female\\WorgenFemaleNakedPelvisSkin00_08.blp', `texture_2` = 'Character\\Worgen\\Female\\WorgenFemaleNakedTorsoSkin00_08.blp' WHERE `id` = 20610;
UPDATE `charsections` SET `texture_1` = 'Character\\Worgen\\Female\\WorgenFemaleNakedPelvisSkin00_09.blp', `texture_2` = 'Character\\Worgen\\Female\\WorgenFemaleNakedTorsoSkin00_09.blp' WHERE `id` = 20611;
UPDATE `charsections` SET `texture_1` = 'Character\\Worgen\\Female\\WorgenFemaleNakedPelvisSkin00_10.blp', `texture_2` = 'Character\\Worgen\\Female\\WorgenFemaleNakedTorsoSkin00_10.blp' WHERE `id` = 20612;
UPDATE `charsections` SET `texture_1` = 'Character\\Worgen\\Female\\WorgenFemaleNakedPelvisSkin00_11.blp', `texture_2` = 'Character\\Worgen\\Female\\WorgenFemaleNakedTorsoSkin00_11.blp' WHERE `id` = 20613;

-- [F-030] worgen male hair-colour coat (CharSections race 12 gender 0, base_section 11, type 0, keyed by HAIR colour)
-- ACI-460 (2026-12-21): the shoulder fur at the base of the mane (bake region TorsoUpper) follows the hair colour. No
-- stock layer keyed by hair colour reaches the torso; the client (wowdecomp-client, VARIATION_HAIR_COAT) pastes
-- texture_1 as a full-atlas layer over the skin, under markings, reloaded on every hair colour change. Older clients
-- skip base_section 11. Textures: Scripts/Character Skins/worgen_male_hair_colour.py (COAT_REGION).
DELETE FROM `charsections` WHERE `id` BETWEEN 113500 AND 113504;
INSERT INTO `charsections` (`id`, `race`, `gender`, `base_section`, `texture_1`, `texture_2`, `texture_3`, `flags`, `type`, `color_index`) VALUES
(113500, 12, 0, 11, 'Character\\Worgen\\Male\\WorgenMaleCoat00_00.blp', '', '', 17, 0, 0),
(113501, 12, 0, 11, 'Character\\Worgen\\Male\\WorgenMaleCoat00_01.blp', '', '', 17, 0, 1),
(113502, 12, 0, 11, 'Character\\Worgen\\Male\\WorgenMaleCoat00_02.blp', '', '', 17, 0, 2),
(113503, 12, 0, 11, 'Character\\Worgen\\Male\\WorgenMaleCoat00_03.blp', '', '', 17, 0, 3),
(113504, 12, 0, 11, 'Character\\Worgen\\Male\\WorgenMaleCoat00_04.blp', '', '', 17, 0, 4);
