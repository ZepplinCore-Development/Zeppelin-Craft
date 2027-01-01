-- ACI-590 quest 24678 "Knee-Deep": 70631 Swing Torch (SpellVisual 14938, cast kit 13792, used by no
-- other spell) kept the main hand weapon in the swinging hand together with the torch. The kit's
-- animation 17 (Attack1H) has AnimationData weapon flag 32 = "weapon drawn": the client draws the
-- weapon for it (CGUnit_C::UpdateHandItemAnimEffects), whatever the spell says. 107 (AttackThrown,
-- an overhand right-hand swing) has flag 16 = "hands empty": the weapon goes to its sheathed place.
-- It is the animation stock gives this same torch (kits 8188 and 8224). Not 16 (AttackUnarmed): it has
-- flag 16 too, but the client keeps an equipped weapon in the hand for that one (ResolveSheathState).
-- The torch (effect 3032) moves from the spell hand (attachment 22) to the weapon slot (attachment 1), as
-- in stock kit 8224: the client then also sheathes the weapon when the kit starts, and the worgen male,
-- whose attachment 22 is turned away from his grip, holds the torch the way he holds a weapon.
UPDATE spellvisualkit SET
  anim_id = 107,
  right_hand_effect = 0,
  right_weapon_effect = 3032
WHERE id = 13792;
