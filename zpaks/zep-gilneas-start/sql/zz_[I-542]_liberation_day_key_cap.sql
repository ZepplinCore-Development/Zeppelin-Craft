-- ACI-542 Liberation Day (24575): one Slaver's Key per villager still to free.
-- Slaver's Key 85115 is consumed on use (spellcharges_1 -1, Cata data), and the stock
-- quest-drop cap (ItemDropQuantity2 5 -> drop while held < 5) refills the keyring after
-- every use, so a player ends 24575 with spare keys and can open a 6th Ball and Chain.
-- These conditions let 37701 drop the key only while keys held < villagers left:
-- ElseGroup k = objective 0 progress is k AND the player does NOT hold (5 - k) keys.
-- Loot conditions are re-checked when the key is taken (Player::StoreLootItem), so two
-- open corpses cannot overshoot. Progress 5 matches no group: no key.
DELETE FROM conditions WHERE SourceTypeOrReferenceId = 1 AND SourceGroup = 37701 AND SourceEntry = 85115;
INSERT INTO conditions (SourceTypeOrReferenceId, SourceGroup, SourceEntry, SourceId, ElseGroup, ConditionTypeOrReference, ConditionTarget, ConditionValue1, ConditionValue2, ConditionValue3, NegativeCondition, ErrorType, ErrorTextId, ScriptName, Comment) VALUES
  (1, 37701, 85115, 0, 0, 48, 0, 24575, 0, 0, 0, 0, 0, '', 'Slaver''s Key - 24575 freed 0'),
  (1, 37701, 85115, 0, 0, 2, 0, 85115, 5, 1, 1, 0, 0, '', 'Slaver''s Key - holds fewer than 5');
INSERT INTO conditions (SourceTypeOrReferenceId, SourceGroup, SourceEntry, SourceId, ElseGroup, ConditionTypeOrReference, ConditionTarget, ConditionValue1, ConditionValue2, ConditionValue3, NegativeCondition, ErrorType, ErrorTextId, ScriptName, Comment) VALUES
  (1, 37701, 85115, 0, 1, 48, 0, 24575, 0, 1, 0, 0, 0, '', 'Slaver''s Key - 24575 freed 1'),
  (1, 37701, 85115, 0, 1, 2, 0, 85115, 4, 1, 1, 0, 0, '', 'Slaver''s Key - holds fewer than 4');
INSERT INTO conditions (SourceTypeOrReferenceId, SourceGroup, SourceEntry, SourceId, ElseGroup, ConditionTypeOrReference, ConditionTarget, ConditionValue1, ConditionValue2, ConditionValue3, NegativeCondition, ErrorType, ErrorTextId, ScriptName, Comment) VALUES
  (1, 37701, 85115, 0, 2, 48, 0, 24575, 0, 2, 0, 0, 0, '', 'Slaver''s Key - 24575 freed 2'),
  (1, 37701, 85115, 0, 2, 2, 0, 85115, 3, 1, 1, 0, 0, '', 'Slaver''s Key - holds fewer than 3');
INSERT INTO conditions (SourceTypeOrReferenceId, SourceGroup, SourceEntry, SourceId, ElseGroup, ConditionTypeOrReference, ConditionTarget, ConditionValue1, ConditionValue2, ConditionValue3, NegativeCondition, ErrorType, ErrorTextId, ScriptName, Comment) VALUES
  (1, 37701, 85115, 0, 3, 48, 0, 24575, 0, 3, 0, 0, 0, '', 'Slaver''s Key - 24575 freed 3'),
  (1, 37701, 85115, 0, 3, 2, 0, 85115, 2, 1, 1, 0, 0, '', 'Slaver''s Key - holds fewer than 2');
INSERT INTO conditions (SourceTypeOrReferenceId, SourceGroup, SourceEntry, SourceId, ElseGroup, ConditionTypeOrReference, ConditionTarget, ConditionValue1, ConditionValue2, ConditionValue3, NegativeCondition, ErrorType, ErrorTextId, ScriptName, Comment) VALUES
  (1, 37701, 85115, 0, 4, 48, 0, 24575, 0, 4, 0, 0, 0, '', 'Slaver''s Key - 24575 freed 4'),
  (1, 37701, 85115, 0, 4, 2, 0, 85115, 1, 1, 1, 0, 0, '', 'Slaver''s Key - holds fewer than 1');
