-- ACI-499: Darkflight (68992) is not a creation racial in Gilneas. Cata teaches it with 95759 "Learn Darkflight"
-- when the character becomes a worgen; the worgen racial line (789) here auto-learned it at first login
-- (acquire_method 2), so a human-form Gilnean could cast it. 0 = learned only by a spell / quest:
-- 14222 Last Stand rewards 95759 (zz_[I-499]_darkflight.sql), worgen death knights get it at creation.
UPDATE skilllineability SET acquire_method = 0 WHERE id = 21984;
