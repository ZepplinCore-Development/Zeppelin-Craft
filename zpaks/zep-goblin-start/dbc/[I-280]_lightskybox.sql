-- ACI-280: black sky over Kezan (goblin intro flythrough and in world).
-- Kezan's lights (2782 params 891, 2783 params 864) use LightSkybox 133 KezanSkyBox.
-- Flags 1 (time-synced, no 0x2) make the client skip the procedural sky dome and draw
-- only the skybox model (DayNight::RenderSky: drawObjects = false). Our KezanSkyBox.m2
-- is a lossy downport: the Cata 0x8012/0x8016 multi-layer batches (day/dusk/night bowl,
-- cloud masks) were cut to their first layer, so the bowl is transparent outside
-- ~09:00-15:00 and the sky draws black. 0x2 = combine procedural sky and skybox
-- (as Lost Isles' 130/131), so the Kezan sky colours from LightIntBand always draw
-- under the skybox layers. Stock-to-us row (defined in patch-open-azeroth BASE): UPDATE.
UPDATE lightskybox SET flags = 3 WHERE id = 133;
