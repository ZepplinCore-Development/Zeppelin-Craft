-- ACI-691: Dragonmaw Foreman 23376 (display 21441) wears the fel orc mesh, but its stock bake was made with orc skin
-- files and PATCH-Q's copy with the HD orc layout: a stretched face, tusks and spikes in hair colours. Own bake from the
-- fel orc skin and the row's clothes: `zep wardrobe fel-orc-bake 14575 --tone 0`.
UPDATE creaturedisplayinfoextra SET texture = 'CreatureDisplayExtra-14575_FelOrc.blp' WHERE id = 14575;
