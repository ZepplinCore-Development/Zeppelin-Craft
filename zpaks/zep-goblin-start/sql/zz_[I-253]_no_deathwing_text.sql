-- ACI-253: Kezan text without Deathwing / dragon (WotLK setting).
-- Mount Kajaro erupting on its own drives the evacuation instead.
-- Stock-generated rows (zz_[AUTO,F-011]) are overridden here: one UPDATE per ID per table.

-- 24520 Give Sassy the News (Coach Crosscheck -> Sassy Hardwrench)
UPDATE quest_template SET
  QuestDescription = 'I''d celebrate with you, $N, but did you feel that? Ol'' Mount Kajaro just blew its top in the middle of the game! I... uh... I think I''m gonna grab my stuff and get on the first ship leaving the island!$B$BAnyways, you should probably head back to headquarters and let Sassy know that you won the footbomb title for us. I''m sure she''ll also want to know that the volcano is waking up.$B$BGood luck!'
WHERE ID = 24520;

UPDATE quest_offer_reward SET
  RewardText = 'You''re kidding, right?! The VOLCANO?!!!$B$B<Sassy looks panicked for a moment.>$B$BOkay, this''ll work out just fine. We''ll throw your party and by the time it''s over, I''m sure that Kajaro will have settled down and the ground will stop shaking.$B$BIf not, we can always charter a ship off of the island.'
WHERE ID = 24520;

-- 24503 / 28414 Fourth and Goal
UPDATE quest_offer_reward SET
  RewardText = 'Uh... you did it, kid. You REALLY did it! We won the game and....$B$BDID YOU SEE THAT MOUNTAIN BLOW?!!!'
WHERE ID = 24503;

UPDATE quest_offer_reward SET
  RewardText = 'Uh... you did it, kid. You REALLY did it! We won the game and....$B$BDID YOU SEE THAT MOUNTAIN BLOW?!!!'
WHERE ID = 28414;

-- 14113 / 14153 Life of the Party
UPDATE quest_template SET
  QuestDescription = 'Oh my gosh, babe! Everyone is here! Who cares about some grumpy old volcano?$B$BWe setup the party around the pool. Sounds like they''re having a great time. You are going to look so good!$B$BWhy don''t you head over to the pool and keep everyone entertained? I''ll join you in a moment... I just have to slip into something even more amazing!'
WHERE ID = 14113;

UPDATE quest_template SET
  QuestDescription = 'Oh wow, baby! Everyone is here! Who cares about some grumpy old volcano?$B$BWe setup the party around the pool. Sounds like they''re having a great time already. You are going to look so fine!$B$BWhy don''t you head over to the pool and keep everyone entertained? I''ll join you in a moment... I just have to grab my stuff.'
WHERE ID = 14153;

-- 14120 A Bazillion Macaroons?!
UPDATE quest_template SET
  QuestDescription = 'You''re an extremely ambitious young goblin, $N. Maybe a little too ambitious for your own good. I see a lot of myself in you when I was your age.$B$BI have a proposition. You might have noticed that Mount Kajaro is exploding. Everyone on Kezan is going to die!$B$BBut, if you bring me a bazillion macaroons before my yacht leaves the island, I''ll make sure that you''re one of the lucky few to escape.$B$BIf you want to live, you better hurry and figure out how to get me my moolah!'
WHERE ID = 14120;

-- Coach Crosscheck 37106 group 2 (after Fourth and Goal). BroadcastTextId 0: Text is what is said.
UPDATE creature_text SET
  Text = 'You got the juice, kid. That''s for sure! Too bad that volcano had to go and ruin everything. No matter. You made us proud. Now get back to headquarters.'
WHERE CreatureID = 37106 AND GroupID = 2 AND ID = 0;
