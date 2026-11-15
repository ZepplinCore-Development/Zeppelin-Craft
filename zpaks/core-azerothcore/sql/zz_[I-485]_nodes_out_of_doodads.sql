-- I-485: herb / ore nodes moved out of the doodad M2 that hid them
-- (zep world terrain nodes: herb INSIDE at any depth, ore INSIDE >= 1 yd; calibrated in F-219),
-- plus two CLIP nodes seen half-hidden in game: Truesilver 216491, Terocone 40373.
-- New spot = nearest client ground clear of every doodad mesh, bush leaf card and rock ledge overhead,
-- on the navmesh, no water / WMO / gameobject within 2.5 yd (Scripts/node_overlap/relocate.py).
-- Position only; rotation and pool membership unchanged.

-- Silverleaf (map 0): was 6279.70 -5383.28 163.07, moved 2.5 yd
UPDATE gameobject SET position_x = 6278.2305, position_y = -5385.3025, position_z = 162.0751 WHERE guid = 200005;
-- Silverleaf (map 0): was 7060.01 -5637.67 122.95, moved 1.0 yd
UPDATE gameobject SET position_x = 7059.1440, position_y = -5637.1700, position_z = 123.3245 WHERE guid = 200032;
-- Silverleaf (map 0): was 6998.37 -5034.59 29.38, moved 1.5 yd
UPDATE gameobject SET position_x = 6996.8700, position_y = -5034.5900, position_z = 30.0755 WHERE guid = 200040;
-- Silverleaf (map 0): was 6251.72 -5688.82 150.84, moved 3.0 yd
UPDATE gameobject SET position_x = 6251.9084, position_y = -5691.8141, position_z = 152.4087 WHERE guid = 200048;
-- Silverleaf (map 0): was 6539.11 -5115.27 99.19, moved 1.5 yd
UPDATE gameobject SET position_x = 6537.6100, position_y = -5115.2700, position_z = 99.5224 WHERE guid = 200077;
-- Silverleaf (map 0): was 6498.19 -5276.38 126.76, moved 3.0 yd
UPDATE gameobject SET position_x = 6501.1900, position_y = -5276.3800, position_z = 125.3178 WHERE guid = 200080;
-- Silverleaf (map 0): was 7473.12 -5882.49 3.54, moved 1.5 yd
UPDATE gameobject SET position_x = 7473.1200, position_y = -5883.9900, position_z = 3.4135 WHERE guid = 200083;
-- Silverleaf (map 0): was 5255.50 -5782.05 158.25, moved 1.0 yd
UPDATE gameobject SET position_x = 5256.5000, position_y = -5782.0500, position_z = 158.2883 WHERE guid = 200353;
-- Silverleaf (map 0): was 5119.50 -5682.30 151.71, moved 1.5 yd
UPDATE gameobject SET position_x = 5121.0000, position_y = -5682.3000, position_z = 151.4070 WHERE guid = 200384;
-- Briarthorn (map 0): was 4492.71 -5252.23 55.21, moved 7.5 yd
UPDATE gameobject SET position_x = 4494.5899, position_y = -5244.9694, position_z = 54.7679 WHERE guid = 200487;
-- Briarthorn (map 0): was 5219.27 -5647.45 148.72, moved 12.0 yd
UPDATE gameobject SET position_x = 5222.9782, position_y = -5658.8627, position_z = 148.1594 WHERE guid = 200499;
-- Briarthorn (map 0): was 5388.75 -5798.97 190.75, moved 5.0 yd
UPDATE gameobject SET position_x = 5386.0322, position_y = -5803.1668, position_z = 190.2207 WHERE guid = 200513;
-- Tin Vein (map 0): was 4947.22 -5417.53 57.32, moved 2.5 yd
UPDATE gameobject SET position_x = 4946.4475, position_y = -5419.9076, position_z = 58.5909 WHERE guid = 200613;
-- Silver Vein (map 0): was 4947.22 -5417.53 57.32, moved 2.5 yd
UPDATE gameobject SET position_x = 4946.4475, position_y = -5419.9076, position_z = 58.5909 WHERE guid = 200630;
-- Earthroot (map 0): was 2986.87 180.86 1.90, moved 4.0 yd
UPDATE gameobject SET position_x = 2985.5617, position_y = 177.0770, position_z = 2.0498 WHERE guid = 201633;
-- Briarthorn (map 0): was -471.57 -380.56 50.82, moved 1.0 yd
UPDATE gameobject SET position_x = -471.0670, position_y = -379.6920, position_z = 50.9836 WHERE guid = 202209;
-- Earthroot (map 0): was -9503.87 -2112.98 101.67, moved 4.5 yd
UPDATE gameobject SET position_x = -9502.9219, position_y = -2117.3790, position_z = 101.8441 WHERE guid = 206759;
-- Earthroot (map 0): was -9614.35 -2156.73 73.63, moved 3.5 yd
UPDATE gameobject SET position_x = -9614.1605, position_y = -2153.2351, position_z = 72.9287 WHERE guid = 206761;
-- Earthroot (map 0): was -9655.55 -2019.22 56.70, moved 6.0 yd
UPDATE gameobject SET position_x = -9656.6743, position_y = -2025.1137, position_z = 57.3192 WHERE guid = 206762;
-- Briarthorn (map 0): was -9596.23 -2701.20 59.46, moved 1.5 yd
UPDATE gameobject SET position_x = -9594.9310, position_y = -2700.4500, position_z = 59.3936 WHERE guid = 206848;
-- Bruiseweed (map 0): was -9678.27 -2176.02 59.39, moved 2.0 yd
UPDATE gameobject SET position_x = -9676.4222, position_y = -2175.2546, position_z = 59.5611 WHERE guid = 206873;
-- Bruiseweed (map 0): was -9174.59 -3245.70 102.28, moved 3.5 yd
UPDATE gameobject SET position_x = -9172.9506, position_y = -3248.7923, position_z = 101.5959 WHERE guid = 206874;
-- Copper Vein (map 0): was -9623.88 -2158.55 69.89, moved 3.5 yd
UPDATE gameobject SET position_x = -9625.1755, position_y = -2155.2986, position_z = 68.8470 WHERE guid = 206908;
-- Grave Moss (map 0): was -10565.10 228.28 29.47, moved 1.0 yd
UPDATE gameobject SET position_x = -10564.6000, position_y = 229.1490, position_z = 29.3451 WHERE guid = 207779;
-- Earthroot (map 1): was 9321.90 1359.37 1294.41, moved 2.0 yd
UPDATE gameobject SET position_x = 9321.9000, position_y = 1357.3700, position_z = 1294.1655 WHERE guid = 10457;
-- Earthroot (map 1): was 1234.46 -4130.65 26.20, moved 2.0 yd
UPDATE gameobject SET position_x = 1232.4600, position_y = -4130.6500, position_z = 25.9553 WHERE guid = 21871;
-- Earthroot (map 1): was 944.38 -4231.94 -6.23, moved 3.0 yd
UPDATE gameobject SET position_x = 944.5644, position_y = -4234.9341, position_z = -6.1274 WHERE guid = 21877;
-- Earthroot (map 1): was 912.64 -4033.78 -11.54, moved 1.0 yd
UPDATE gameobject SET position_x = 913.6380, position_y = -4033.7800, position_z = -11.9439 WHERE guid = 21879;
-- Earthroot (map 1): was 459.59 -4523.14 50.90, moved 3.0 yd
UPDATE gameobject SET position_x = 456.8047, position_y = -4524.2444, position_z = 51.1291 WHERE guid = 21888;
-- Earthroot (map 1): was 1313.98 -4928.83 9.16, moved 3.0 yd
UPDATE gameobject SET position_x = 1311.5529, position_y = -4927.0666, position_z = 9.2872 WHERE guid = 21890;
-- Earthroot (map 1): was 1256.75 -4683.24 16.38, moved 1.5 yd
UPDATE gameobject SET position_x = 1255.4510, position_y = -4683.9900, position_z = 16.3736 WHERE guid = 21891;
-- Earthroot (map 1): was 663.15 -4806.97 26.25, moved 1.5 yd
UPDATE gameobject SET position_x = 664.6500, position_y = -4806.9700, position_z = 26.2136 WHERE guid = 21894;
-- Earthroot (map 1): was 223.02 -5020.50 15.02, moved 2.0 yd
UPDATE gameobject SET position_x = 223.7854, position_y = -5022.3478, position_z = 14.7339 WHERE guid = 21897;
-- Earthroot (map 1): was 191.52 -4436.94 33.91, moved 2.5 yd
UPDATE gameobject SET position_x = 190.7475, position_y = -4434.5624, position_z = 34.2027 WHERE guid = 21898;
-- Earthroot (map 1): was 52.99 -4088.75 59.80, moved 2.0 yd
UPDATE gameobject SET position_x = 54.8396, position_y = -4087.9846, position_z = 59.6096 WHERE guid = 21902;
-- Earthroot (map 1): was 34.83 -4923.91 13.55, moved 5.0 yd
UPDATE gameobject SET position_x = 29.9566, position_y = -4925.0493, position_z = 13.8434 WHERE guid = 21903;
-- Earthroot (map 1): was -116.04 -4694.84 29.53, moved 5.0 yd
UPDATE gameobject SET position_x = -115.0870, position_y = -4699.7485, position_z = 29.2360 WHERE guid = 21908;
-- Earthroot (map 1): was -318.70 -4857.84 40.72, moved 2.0 yd
UPDATE gameobject SET position_x = -320.1122, position_y = -4859.2542, position_z = 40.6506 WHERE guid = 21910;
-- Earthroot (map 1): was -675.50 -4823.73 35.99, moved 2.0 yd
UPDATE gameobject SET position_x = -677.3458, position_y = -4822.9646, position_z = 35.9396 WHERE guid = 21912;
-- Earthroot (map 1): was -759.61 -4672.28 39.17, moved 5.0 yd
UPDATE gameobject SET position_x = -754.8400, position_y = -4670.7714, position_z = 39.2602 WHERE guid = 21913;
-- Earthroot (map 1): was -861.30 -4725.50 28.72, moved 2.0 yd
UPDATE gameobject SET position_x = -863.1438, position_y = -4724.7346, position_z = 29.0804 WHERE guid = 21915;
-- Earthroot (map 1): was -1004.58 -4805.93 12.90, moved 3.0 yd
UPDATE gameobject SET position_x = -1007.0071, position_y = -4804.1666, position_z = 12.9447 WHERE guid = 21916;
-- Silverleaf (map 1): was 135.73 -4484.05 36.54, moved 4.5 yd
UPDATE gameobject SET position_x = 132.0057, position_y = -4481.5301, position_z = 36.9394 WHERE guid = 55796;
-- Copper Vein (map 1): was 958.34 -4793.02 18.79, moved 7.5 yd
UPDATE gameobject SET position_x = 961.6410, position_y = -4786.2865, position_z = 20.1804 WHERE guid = 76102;
-- Copper Vein (map 1): was 894.40 -4080.42 26.55, moved 13.5 yd
UPDATE gameobject SET position_x = 886.1961, position_y = -4091.1398, position_z = 26.1182 WHERE guid = 76128;
-- Silverleaf (map 1): was 8308.34 6770.23 19.95, moved 6.5 yd
UPDATE gameobject SET position_x = 8312.8006, position_y = 6774.9579, position_z = 21.9400 WHERE guid = 210296;
-- Silverleaf (map 1): was 8130.93 6619.23 49.50, moved 1.5 yd
UPDATE gameobject SET position_x = 8132.4300, position_y = 6619.2300, position_z = 49.5016 WHERE guid = 210300;
-- Silverleaf (map 1): was 7581.22 5918.23 28.99, moved 3.0 yd
UPDATE gameobject SET position_x = 7583.8489, position_y = 5919.6753, position_z = 29.4825 WHERE guid = 210335;
-- Briarthorn (map 1): was 8094.42 6552.63 25.89, moved 2.0 yd
UPDATE gameobject SET position_x = 8092.5722, position_y = 6553.3954, position_z = 26.3811 WHERE guid = 210475;
-- Briarthorn (map 1): was 8045.25 6413.53 28.48, moved 1.5 yd
UPDATE gameobject SET position_x = 8045.2500, position_y = 6412.0300, position_z = 28.3917 WHERE guid = 210496;
-- Briarthorn (map 1): was 7069.98 6742.43 43.58, moved 1.5 yd
UPDATE gameobject SET position_x = 7069.9800, position_y = 6743.9300, position_z = 43.3578 WHERE guid = 210521;
-- Silverleaf (map 1): was 4454.55 468.08 50.98, moved 1.5 yd
UPDATE gameobject SET position_x = 4453.0500, position_y = 468.0770, position_z = 50.7232 WHERE guid = 210782;
-- Bruiseweed (map 1): was 5686.29 139.60 31.66, moved 2.5 yd
UPDATE gameobject SET position_x = 5686.2900, position_y = 142.1000, position_z = 31.3284 WHERE guid = 210919;
-- Bruiseweed (map 1): was 4542.48 571.96 3.25, moved 3.0 yd
UPDATE gameobject SET position_x = 4545.4800, position_y = 571.9570, position_z = 1.6906 WHERE guid = 210927;
-- Bruiseweed (map 1): was 6698.34 -5.05 43.10, moved 1.0 yd
UPDATE gameobject SET position_x = 6697.3400, position_y = -5.0450, position_z = 43.0984 WHERE guid = 210931;
-- Bruiseweed (map 1): was 3857.22 -193.43 2.83, moved 3.0 yd
UPDATE gameobject SET position_x = 3855.9427, position_y = -196.1415, position_z = 3.1611 WHERE guid = 212094;
-- Bruiseweed (map 1): was 2596.90 -2138.99 194.33, moved 4.0 yd
UPDATE gameobject SET position_x = 2594.9000, position_y = -2135.5259, position_z = 194.9079 WHERE guid = 212122;
-- Silverleaf (map 1): was 194.27 -2543.79 91.67, moved 3.0 yd
UPDATE gameobject SET position_x = 194.4614, position_y = -2546.7841, position_z = 91.6667 WHERE guid = 213160;
-- Briarthorn (map 1): was -1593.21 -3592.77 91.84, moved 9.0 yd
UPDATE gameobject SET position_x = -1591.1548, position_y = -3584.0078, position_z = 93.0407 WHERE guid = 213369;
-- Briarthorn (map 1): was -1797.42 -2472.61 91.67, moved 4.0 yd
UPDATE gameobject SET position_x = -1794.0550, position_y = -2474.7726, position_z = 91.6667 WHERE guid = 213376;
-- Briarthorn (map 1): was -2093.88 -2132.23 93.84, moved 1.5 yd
UPDATE gameobject SET position_x = -2092.5810, position_y = -2132.9800, position_z = 94.2080 WHERE guid = 213385;
-- Briarthorn (map 1): was -233.34 -3726.62 29.85, moved 5.0 yd
UPDATE gameobject SET position_x = -237.6418, position_y = -3724.0649, position_z = 29.6975 WHERE guid = 213388;
-- Briarthorn (map 1): was -640.46 -3877.07 28.54, moved 4.5 yd
UPDATE gameobject SET position_x = -636.2141, position_y = -3875.5709, position_z = 28.8999 WHERE guid = 213421;
-- Briarthorn (map 1): was 1042.02 -2987.69 91.67, moved 4.0 yd
UPDATE gameobject SET position_x = 1046.0200, position_y = -2987.6900, position_z = 91.6830 WHERE guid = 213429;
-- Briarthorn (map 1): was 714.65 -3508.77 91.83, moved 7.0 yd
UPDATE gameobject SET position_x = 709.0803, position_y = -3504.5338, position_z = 92.6147 WHERE guid = 213445;
-- Briarthorn (map 1): was 794.48 -2997.77 91.67, moved 7.0 yd
UPDATE gameobject SET position_x = 798.4043, position_y = -3003.5638, position_z = 91.6667 WHERE guid = 213448;
-- Briarthorn (map 1): was -232.73 -1805.17 91.96, moved 3.5 yd
UPDATE gameobject SET position_x = -236.0428, position_y = -1806.2876, position_z = 92.0015 WHERE guid = 213464;
-- Briarthorn (map 1): was -2554.90 -2101.11 91.67, moved 7.5 yd
UPDATE gameobject SET position_x = -2548.3424, position_y = -2097.4702, position_z = 91.6667 WHERE guid = 213471;
-- Briarthorn (map 1): was -1852.19 -3679.78 11.35, moved 4.0 yd
UPDATE gameobject SET position_x = -1850.5283, position_y = -3683.4185, position_z = 12.5595 WHERE guid = 213487;
-- Purple Lotus (map 1): was -5561.03 1195.79 27.04, moved 3.5 yd
UPDATE gameobject SET position_x = -5564.3468, position_y = 1196.9076, position_z = 26.8333 WHERE guid = 214820;
-- Purple Lotus (map 1): was -2806.55 2691.49 73.09, moved 2.0 yd
UPDATE gameobject SET position_x = -2805.7846, position_y = 2689.6422, position_z = 73.1830 WHERE guid = 214831;
-- Purple Lotus (map 1): was -2763.84 2632.74 71.47, moved 2.0 yd
UPDATE gameobject SET position_x = -2763.8400, position_y = 2634.7400, position_z = 71.6010 WHERE guid = 214841;
-- Bruiseweed (map 1): was -4971.19 -1936.63 -37.80, moved 1.5 yd
UPDATE gameobject SET position_x = -4969.6900, position_y = -1936.6300, position_z = -38.1678 WHERE guid = 215599;
-- Truesilver Deposit (map 1): was -8376.25 -3071.58 8.40, moved 3.0 yd
UPDATE gameobject SET position_x = -8376.0616, position_y = -3074.5741, position_z = 8.6239 WHERE guid = 216491;
-- Mountain Silversage (map 30): was -416.67 -445.32 51.35, moved 6.0 yd
UPDATE gameobject SET position_x = -418.5211, position_y = -439.6137, position_z = 46.3233 WHERE guid = 657767;
-- Dreaming Glory (map 530): was 2715.81 5426.46 137.30, moved 3.0 yd
UPDATE gameobject SET position_x = 2712.8337, position_y = 5426.8360, position_z = 137.2993 WHERE guid = 21440;
-- Terocone (map 530): was -2468.69 5333.64 0.95, moved 4.0 yd
UPDATE gameobject SET position_x = -2468.4997, position_y = 5329.6445, position_z = 0.6000 WHERE guid = 40373;
