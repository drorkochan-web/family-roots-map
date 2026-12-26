"""Front lines of the two world wars -> lib/fronts.json

Each line was traced by hand, in pixels, on a published map. The pixels become latitude and
longitude through the towns marked on that same map (a polynomial fitted to their real
coordinates), so the source maps themselves are not needed to run this. The lines are
approximate: within roughly 10 km on the World War I maps and 25 km on the others.

Source maps, all on Wikimedia Commons:
- West Point atlas maps (US Military Academy) and the "Atlas of the World Battle Fronts in
  Semimonthly Phases" (US Army Map Service, 1945): public domain.
- "Eastern Front 1941-06 to 1941-12" and "1942-05 to 1942-11" and
  "1943-08 to 1944-12" by Gdr and others: CC BY-SA 3.0,
  so the lines of 1939-1942 and 1944 taken from them are under the same licence.

    python3 tools/build_fronts.py        (needs numpy)
"""

import json
import os

import numpy as np

# Real coordinates of the towns used to place the maps
TOWNS = dict(
    Memel=(55.71, 21.13), Tilsit=(55.08, 21.89), Kovno=(54.9, 23.9), Vilna=(54.69, 25.28), Konigsberg=(54.71, 20.5),
    Danzig=(54.35, 18.65), Thorn=(53.01, 18.6), Posen=(52.41, 16.93), Breslau=(51.11, 17.03), Warsaw=(52.23, 21.01),
    Lodz=(51.77, 19.46), Brest=(52.1, 23.7), Bialystok=(53.13, 23.16), Grodno=(53.68, 23.83), Minsk=(53.9, 27.56),
    Baranovichi=(53.13, 26.02), Pinsk=(52.12, 26.1), Luniniec=(52.25, 26.8), Lublin=(51.25, 22.57), Kowel=(51.21,
    24.71), Lutsk=(50.75, 25.33), Rovno=(50.62, 26.25), Dubno=(50.42, 25.74), Lemberg=(49.84, 24.03), Tarnopol=(49.55,
    25.59), Przemysl=(49.78, 22.77), Tarnow=(50.01, 20.99), Cracow=(50.06, 19.94), Gorlice=(49.66, 21.16),
    Stanislau=(48.92, 24.71), Kolomea=(48.53, 25.04), Czernowitz=(48.29, 25.94), Proskurov=(49.42, 26.99),
    Prague=(50.08, 14.43), Brunn=(49.2, 16.61), Berlin=(52.52, 13.4), Dvinsk=(55.87, 26.53), Radviliskis=(55.81,
    23.54), Frankfurt=(52.34, 14.55), Ungvar=(48.62, 22.3), Jaroslau=(50.02, 22.68), Sandomierz=(50.68, 21.75),
    Kielce=(50.87, 20.63), Suwalki=(54.1, 22.93), Augustow=(53.84, 22.98), Plock=(52.55, 19.7), Mlawa=(53.11, 20.38),
    Riga=(56.95, 24.1), Libau=(56.51, 21.01), Budapest=(47.5, 19.05), Bucharest=(44.43, 26.1), Belgrade=(44.8, 20.46),
    Vienna=(48.21, 16.37), Vitebsk=(55.19, 30.2), Kiev=(50.45, 30.52), Constanza=(44.17, 28.64), Jassy=(47.16, 27.59),
    Akkerman=(46.2, 30.35), Gomel=(52.43, 31.0), Narva=(59.38, 28.19), Revel=(59.44, 24.75), Kobryn=(52.21, 24.36),
    Sarny=(51.34, 26.6), Brody=(50.08, 25.15), RavaR=(50.23, 23.62), Kholm=(51.13, 23.48), Helsinki=(60.17, 24.94),
    Leningrad=(59.94, 30.31), Stockholm=(59.33, 18.07), Novgorod=(58.52, 31.27), Demyansk=(57.64, 32.46),
    Kalinin=(56.86, 35.9), Rzhev=(56.26, 34.33), Moscow=(55.75, 37.62), Tula=(54.19, 37.62), Smolensk=(54.78, 32.05),
    Polotsk=(55.49, 28.77), Stettin=(53.43, 14.55), Orsha=(54.51, 30.42), Bryansk=(53.25, 34.37), Orel=(52.97, 36.07),
    Kursk=(51.73, 36.19), Voronezh=(51.67, 39.18), Belgorod=(50.6, 36.59), Kharkov=(49.99, 36.23), Lubny=(50.02,
    33.0), Uman=(48.75, 30.22), Balta=(47.94, 29.62), Odessa=(46.48, 30.73), Dnepropetrovsk=(48.46, 35.04),
    Izyum=(49.21, 37.25), Stalingrad=(48.71, 44.51), Rostov=(47.23, 39.72), Sevastopol=(44.6, 33.53), Yalta=(44.5,
    34.17), Kerch=(45.36, 36.47), Novorossiysk=(44.72, 37.77), Maikop=(44.61, 40.1), Elista=(46.31, 44.27),
    Szeged=(46.25, 20.15), Ploesti=(44.94, 26.02), Grozny=(43.32, 45.7), Zagreb=(45.81, 15.98), VelLuki=(56.34,
    30.55), Oslo=(59.91, 10.75), Copenhagen=(55.68, 12.57), Cologne=(50.94, 6.96), Brussels=(50.85, 4.35),
    Hague=(52.08, 4.3), Paris=(48.86, 2.35), Cherbourg=(49.64, -1.62), Bordeaux=(44.84, -0.58), Marseille=(43.3,
    5.37), Bern=(46.95, 7.45), Munich=(48.14, 11.58), Trieste=(45.65, 13.78), Milan=(45.46, 9.19), Istanbul=(41.01,
    28.98), Sofia=(42.7, 23.32), Rome=(41.9, 12.5), Athens=(37.98, 23.73), London=(51.51, -0.13), Edinburgh=(55.95,
    -3.19), Ankara=(39.93, 32.86), Palermo=(38.12, 13.36), Hamburg=(53.55, 9.99), Bremen=(53.08, 8.8), Pilsen=(49.75,
    13.38), Dresden=(51.05, 13.74), Leipzig=(51.34, 12.37), Nurnberg=(49.45, 11.08), Stuttgart=(48.78, 9.18),
    Lyon=(45.76, 4.84), Venice=(45.44, 12.33), Zhitomir=(50.25, 28.66), KrivoiRog=(47.91, 33.39), Salonika=(40.64,
    22.94), Adrianople=(41.68, 26.56)
)

# One entry per source map: its size, the towns as they appear on it, and the traced lines (x, y in pixels)
MAPS = {
    "wp28": dict(
        file="EasternFront1914a.jpg",
        size=(1242, 961),
        degree=2,
        towns=dict(
            Memel=(634, 37), Tilsit=(681, 117), Kovno=(829, 139), Vilna=(920, 157), Konigsberg=(586, 157),
            Danzig=(455, 198), Thorn=(453, 357), Posen=(322, 424), Breslau=(322, 579), Warsaw=(619, 453), Lodz=(508,
            507), Brest=(820, 471), Bialystok=(776, 347), Grodno=(822, 282), Minsk=(1084, 243), Baranovichi=(984,
            343), Pinsk=(996, 461), Luniniec=(1048, 441), Lublin=(737, 574), Kowel=(893, 573), Lutsk=(943, 626),
            Rovno=(1013, 638), Dubno=(976, 664), Lemberg=(851, 739), Tarnopol=(973, 765), Przemysl=(756, 748),
            Tarnow=(617, 718), Cracow=(540, 712), Gorlice=(632, 761), Stanislau=(908, 847), Kolomea=(940, 888),
            Czernowitz=(1009, 915), Proskurov=(1081, 773), Prague=(118, 686), Brunn=(277, 803), Berlin=(67, 393),
            Dvinsk=(997, 18), Radviliskis=(795, 23), Frankfurt=(150, 424), Ungvar=(722, 887), Jaroslau=(754, 715),
            Sandomierz=(674, 643), Kielce=(595, 628), Suwalki=(756, 236), Augustow=(763, 266), Plock=(528, 415),
            Mlawa=(578, 347)
        ),
        lines={
            "1914-09": [
                (600, 693), (625, 735), (660, 765), (715, 800), (767, 850)
            ],
        },
    ),
    "wp29": dict(
        file="EasternFront1914b.jpg",
        size=(1242, 961),
        degree=2,
        towns=dict(
            Memel=(630, 35), Tilsit=(677, 115), Kovno=(825, 137), Vilna=(916, 155), Konigsberg=(582, 155),
            Danzig=(451, 196), Thorn=(449, 355), Posen=(318, 422), Breslau=(318, 577), Warsaw=(615, 451), Lodz=(504,
            505), Brest=(816, 469), Bialystok=(772, 345), Grodno=(818, 280), Minsk=(1080, 241), Baranovichi=(980,
            341), Pinsk=(992, 459), Luniniec=(1044, 439), Lublin=(733, 572), Kowel=(889, 571), Lutsk=(939, 624),
            Rovno=(1009, 636), Dubno=(972, 662), Lemberg=(847, 737), Tarnopol=(969, 763), Przemysl=(752, 746),
            Tarnow=(613, 716), Cracow=(536, 710), Gorlice=(628, 759), Stanislau=(904, 845), Kolomea=(936, 886),
            Czernowitz=(1005, 913), Proskurov=(1077, 771), Prague=(114, 684), Brunn=(273, 801), Berlin=(63, 391),
            Dvinsk=(993, 16), Radviliskis=(791, 21), Frankfurt=(146, 422), Ungvar=(718, 885), Jaroslau=(750, 713),
            Sandomierz=(670, 641), Kielce=(591, 626), Suwalki=(752, 234), Augustow=(759, 264), Plock=(524, 413),
            Mlawa=(574, 345)
        ),
        lines={
            "1914-11p": [
                (751, 140), (746, 175), (738, 200), (742, 225), (735, 250), (726, 290)
            ],
            "1914-11g": [
                (604, 342), (560, 378), (520, 410), (480, 450), (458, 475), (450, 505), (462, 528), (498, 548), (535,
                570), (570, 600), (603, 640), (617, 680), (625, 725), (645, 765), (690, 805), (762, 862)
            ],
        },
    ),
    "wp31": dict(
        file="EasternFront1915b.jpg",
        size=(1242, 961),
        degree=2,
        towns=dict(
            Memel=(634, 37), Tilsit=(681, 117), Kovno=(829, 139), Vilna=(920, 157), Konigsberg=(586, 157),
            Danzig=(455, 198), Thorn=(453, 357), Posen=(322, 424), Breslau=(322, 579), Warsaw=(619, 453), Lodz=(508,
            507), Brest=(820, 471), Bialystok=(776, 347), Grodno=(822, 282), Minsk=(1084, 243), Baranovichi=(984,
            343), Pinsk=(996, 461), Luniniec=(1048, 441), Lublin=(737, 574), Kowel=(893, 573), Lutsk=(943, 626),
            Rovno=(1013, 638), Dubno=(976, 664), Lemberg=(851, 739), Tarnopol=(973, 765), Przemysl=(756, 748),
            Tarnow=(617, 718), Cracow=(540, 712), Gorlice=(632, 761), Stanislau=(908, 847), Kolomea=(940, 888),
            Czernowitz=(1009, 915), Proskurov=(1081, 773), Prague=(118, 686), Brunn=(277, 803), Berlin=(67, 393),
            Dvinsk=(997, 18), Radviliskis=(795, 23), Frankfurt=(150, 424), Ungvar=(722, 887), Jaroslau=(754, 715),
            Sandomierz=(674, 643), Kielce=(595, 628), Suwalki=(756, 236), Augustow=(763, 266), Plock=(528, 415),
            Mlawa=(578, 347)
        ),
        lines={
            "1915-05": [
                (632, 14), (655, 38), (690, 78), (728, 103), (750, 125), (770, 150), (779, 182), (778, 215), (766,
                262), (735, 296), (680, 306), (625, 322), (578, 349), (540, 385), (524, 408), (535, 440), (553, 468),
                (560, 487), (561, 530), (564, 575), (575, 625), (592, 675), (612, 722), (634, 765), (680, 805), (735,
                838), (800, 860), (870, 880), (935, 891), (972, 893)
            ],
            "1915-09": [
                (980, 14), (988, 50), (1005, 78), (1024, 100), (1027, 118), (1015, 135), (998, 155), (994, 180), (988,
                215), (985, 260), (990, 292), (984, 343), (985, 390), (990, 430), (1000, 460), (1001, 485), (988,
                530), (985, 580), (975, 615), (966, 650), (964, 705), (962, 770), (958, 830), (957, 870), (972, 893),
                (1005, 900), (1015, 935)
            ],
        },
    ),
    "wp35": dict(
        file="EasternFront1916b.jpg",
        size=(1242, 961),
        degree=2,
        towns=dict(
            Brest=(653, 110), Kobryn=(733, 87), Luniniec=(1051, 62), Pinsk=(960, 96), Sarny=(1024, 244), Kowel=(780,
            288), Lutsk=(865, 379), Rovno=(988, 402), Dubno=(922, 445), Brody=(850, 516), RavaR=(653, 491),
            Lemberg=(703, 575), Tarnopol=(917, 623), Proskurov=(1102, 637), Stanislau=(804, 760), Czernowitz=(974,
            880), Kholm=(628, 311)
        ),
        lines={
            "1916-06s": [
                (954, 24), (950, 70), (966, 98), (950, 130), (962, 180), (950, 245), (950, 300), (938, 350), (925,
                420), (912, 470), (903, 560), (903, 640), (912, 720), (925, 790), (950, 815), (980, 850)
            ],
            "1916-09s": [
                (948, 126), (918, 146), (888, 166), (872, 205), (850, 230), (838, 270), (828, 305), (806, 335), (797,
                370), (799, 410), (820, 455), (845, 500), (850, 560), (846, 600), (832, 640), (817, 690), (814, 735),
                (800, 780), (796, 815), (803, 855), (835, 905), (856, 942)
            ],
        },
    ),
    "wp41b": dict(
        file="EasternFront1917.jpg",
        size=(620, 948),
        degree=2,
        towns=dict(
            Riga=(324, 195), Dvinsk=(399, 248), Libau=(229, 225), Memel=(234, 262), Warsaw=(231, 450), Brest=(327,
            469), Pinsk=(401, 449), Minsk=(437, 353), Lutsk=(375, 531), Rovno=(411, 535), Czernowitz=(410, 660),
            Budapest=(163, 703), Belgrade=(215, 853), Vienna=(66, 666), Danzig=(155, 340), Vitebsk=(514, 280),
            Kiev=(562, 527), Jassy=(478, 712), Kovno=(318, 306), Vilna=(361, 318), Akkerman=(579, 755), Gomel=(560,
            420), Narva=(422, 58), Revel=(334, 61), Posen=(90, 443), Baranovichi=(395, 396), Cracow=(205, 570)
        ),
        lines={
            "1917-01": [
                (308, 197), (316, 207), (330, 211), (350, 213), (370, 220), (385, 227), (398, 243), (406, 265), (410,
                290), (411, 315), (405, 345), (404, 390), (404, 430), (408, 455), (398, 470), (383, 490), (377, 525),
                (376, 555), (373, 600), (367, 640), (370, 665), (383, 695), (403, 718), (420, 730), (440, 755), (470,
                767), (490, 785), (505, 798), (525, 802), (545, 796), (560, 794)
            ],
            "1917-08s": [
                (376, 555), (395, 575), (412, 600), (424, 635), (421, 670), (421, 720)
            ],
        },
    ),
    "wp41a": dict(
        file="Map_Treaty_of_Brest-Litovsk-en.jpg",
        size=(614, 954),
        degree=2,
        towns=dict(
            Dvinsk=(115, 372), Orsha=(174, 406), Gomel=(197, 450), Moscow=(277, 367), Leningrad=(167, 264),
            Warsaw=(50, 470), Rostov=(376, 552), Belgrade=(42, 673), Bucharest=(150, 670), Sofia=(98, 722),
            Athens=(116, 848), Istanbul=(212, 754), Salonika=(90, 776), Adrianople=(164, 748)
        ),
        lines={
            "1917-12": [
                (96, 338), (103, 355), (115, 372), (130, 383), (136, 410), (133, 440), (131, 480), (132, 515), (141,
                540), (139, 570), (141, 592), (158, 612), (185, 628), (198, 636), (218, 627)
            ],
            "1918-03n": [
                (137, 276), (138, 292)
            ],
            "1918-03": [
                (148, 321), (150, 350), (157, 390), (167, 425), (183, 460), (210, 483), (250, 493), (310, 503), (355,
                511), (378, 518), (379, 528), (387, 540), (376, 552)
            ],
        },
    ),
    "gdr41": dict(
        file="Eastern_Front_1941-06_to_1941-12.png",
        size=(1201, 920),
        degree=3,
        towns=dict(
            Helsinki=(447, 20), Leningrad=(585, 38), Stockholm=(256, 53), Riga=(418, 183), Novgorod=(610, 108),
            Demyansk=(645, 158), Kalinin=(743, 188), Rzhev=(701, 231), Moscow=(794, 244), Tula=(803, 323),
            Smolensk=(635, 306), Vitebsk=(583, 284), Polotsk=(540, 271), Vilna=(437, 304), Kovno=(401, 288),
            Konigsberg=(297, 285), Danzig=(229, 300), Stettin=(91, 323), Berlin=(48, 363), Posen=(160, 387),
            Warsaw=(293, 416), Brest=(378, 434), Bialystok=(365, 378), Minsk=(499, 350), Orsha=(583, 319), Gomel=(607,
            427), Bryansk=(705, 380), Orel=(759, 398), Kursk=(770, 459), Voronezh=(862, 457), Belgorod=(788, 515),
            Kharkov=(780, 550), Kiev=(588, 531), Lubny=(666, 550), Lublin=(337, 477), Cracow=(242, 522), Lemberg=(375,
            553), Tarnopol=(430, 574), Uman=(582, 621), Balta=(562, 657), Odessa=(595, 736), Dnepropetrovsk=(741,
            631), Izyum=(818, 587), Stalingrad=(1054, 580), Rostov=(903, 681), Sevastopol=(697, 834), Yalta=(713,
            841), Kerch=(798, 790), Novorossiysk=(852, 817), Maikop=(929, 814), Elista=(1073, 703), Budapest=(195,
            654), Szeged=(222, 723), Belgrade=(228, 801), Bucharest=(428, 836), Ploesti=(424, 807), Vienna=(107, 607),
            Prague=(57, 499), Breslau=(151, 459), Grozny=(1145, 851), Zagreb=(77, 728), Revel=(437, 57)
        ),
        lines={
            "1941-06": [
                (321, 233), (332, 238), (345, 262), (360, 292), (380, 335), (365, 345), (343, 343), (325, 357), (326,
                385), (332, 415), (350, 432), (372, 437), (372, 470), (386, 500), (386, 522), (352, 533), (313, 550),
                (313, 578), (335, 605), (360, 630), (380, 652), (420, 632), (460, 640), (480, 665), (500, 710), (502,
                750), (508, 790), (530, 798), (557, 795)
            ],
            "1941-12": [
                (523, 62), (545, 62), (572, 58), (612, 40), (625, 48), (650, 46), (675, 48), (683, 60), (660, 75),
                (630, 90), (613, 90), (613, 110), (612, 135), (640, 145), (650, 180), (663, 215), (690, 208), (725,
                205), (738, 188), (748, 190), (755, 212), (783, 225), (780, 245), (760, 265), (765, 295), (785, 320),
                (808, 332), (818, 310), (832, 298), (838, 325), (853, 355), (845, 390), (830, 425), (800, 470), (800,
                520), (803, 555), (790, 570), (820, 590), (848, 615), (878, 645), (877, 685)
            ],
        },
    ),
    "gdr42": dict(
        file="Eastern_Front_1942-05_to_1942-11.png",
        size=(1201, 921),
        degree=3,
        towns=dict(
            Helsinki=(447, 20), Leningrad=(585, 38), Stockholm=(256, 53), Riga=(418, 183), Novgorod=(610, 108),
            Demyansk=(645, 158), Kalinin=(743, 188), Rzhev=(701, 231), Moscow=(794, 244), Tula=(803, 323),
            Smolensk=(635, 306), Vitebsk=(583, 284), Polotsk=(540, 271), Vilna=(437, 304), Kovno=(401, 288),
            Konigsberg=(297, 285), Danzig=(229, 300), Stettin=(91, 323), Berlin=(48, 363), Posen=(160, 387),
            Warsaw=(293, 416), Brest=(378, 434), Bialystok=(365, 378), Minsk=(499, 350), Orsha=(583, 319), Gomel=(607,
            427), Bryansk=(705, 380), Orel=(759, 398), Kursk=(770, 459), Voronezh=(862, 457), Belgorod=(788, 515),
            Kharkov=(780, 550), Kiev=(588, 531), Lubny=(666, 550), Lublin=(337, 477), Cracow=(242, 522), Lemberg=(375,
            553), Tarnopol=(430, 574), Uman=(582, 621), Balta=(562, 657), Odessa=(595, 736), Dnepropetrovsk=(741,
            631), Izyum=(818, 587), Stalingrad=(1054, 580), Rostov=(903, 681), Sevastopol=(697, 834), Yalta=(713,
            841), Kerch=(798, 790), Novorossiysk=(852, 817), Maikop=(929, 814), Elista=(1073, 703), Budapest=(195,
            654), Szeged=(222, 723), Belgrade=(228, 801), Bucharest=(428, 836), Ploesti=(424, 807), Vienna=(107, 607),
            Prague=(57, 499), Breslau=(151, 459), Grozny=(1145, 851), Zagreb=(77, 728), Revel=(437, 57)
        ),
        lines={
            "1942-05": [
                (550, 42), (560, 52), (580, 52), (600, 42), (610, 40), (618, 62), (630, 75), (612, 85), (628, 95),
                (612, 112), (622, 135), (645, 155), (648, 170), (625, 158), (597, 163), (612, 185), (590, 235), (600,
                265), (635, 288), (655, 268), (665, 250), (680, 278), (692, 265), (675, 240), (690, 222), (712, 225),
                (716, 265), (700, 330), (700, 347), (740, 355), (765, 372), (767, 395), (778, 415), (792, 440), (803,
                480), (796, 530), (806, 558), (772, 575), (772, 605), (790, 617), (815, 597), (848, 602), (862, 622),
                (878, 650), (873, 692)
            ],
            "1942-11": [
                (550, 42), (560, 52), (580, 52), (600, 42), (610, 40), (618, 62), (630, 75), (612, 85), (628, 95),
                (612, 112), (622, 135), (645, 155), (648, 170), (625, 158), (597, 163), (612, 185), (590, 235), (600,
                265), (635, 288), (655, 268), (665, 250), (680, 278), (692, 265), (675, 240), (690, 222), (712, 225),
                (716, 265), (700, 330), (700, 347), (740, 355), (765, 372), (767, 395), (778, 415), (815, 433), (868,
                443), (875, 490), (895, 515), (940, 550), (1000, 562), (1025, 553), (1050, 565), (1058, 600), (1085,
                650), (1105, 685), (1160, 708), (1155, 725), (1100, 745), (1095, 790), (1133, 825), (1095, 862),
                (1060, 850), (1008, 860), (940, 828), (855, 818)
            ],
        },
    ),
    "gdr44": dict(
        file="Eastern_Front_1943-08_to_1944-12.png",
        size=(1201, 921),
        degree=3,
        towns=dict(
            Helsinki=(447, 20), Leningrad=(585, 38), Stockholm=(256, 53), Riga=(418, 183), Novgorod=(610, 108),
            Demyansk=(645, 158), Kalinin=(743, 188), Rzhev=(701, 231), Moscow=(794, 244), Tula=(803, 323),
            Smolensk=(635, 306), Vitebsk=(583, 284), Polotsk=(540, 271), Vilna=(437, 304), Kovno=(401, 288),
            Konigsberg=(297, 285), Danzig=(229, 300), Stettin=(91, 323), Berlin=(48, 363), Posen=(160, 387),
            Warsaw=(293, 416), Brest=(378, 434), Bialystok=(365, 378), Minsk=(499, 350), Orsha=(583, 319), Gomel=(607,
            427), Bryansk=(705, 380), Orel=(759, 398), Kursk=(770, 459), Voronezh=(862, 457), Belgorod=(788, 515),
            Kiev=(588, 531), Lubny=(666, 550), Lublin=(337, 477), Cracow=(242, 522), Lemberg=(375, 553),
            Tarnopol=(430, 574), Uman=(582, 621), Balta=(562, 657), Odessa=(595, 736), Dnepropetrovsk=(741, 631),
            Izyum=(818, 587), Stalingrad=(1054, 580), Rostov=(903, 681), Sevastopol=(697, 834), Yalta=(713, 841),
            Kerch=(798, 790), Novorossiysk=(852, 817), Maikop=(929, 814), Elista=(1073, 703), Budapest=(195, 654),
            Szeged=(222, 723), Belgrade=(228, 801), Bucharest=(428, 836), Ploesti=(424, 807), Vienna=(107, 607),
            Prague=(57, 499), Breslau=(151, 459), Grozny=(1145, 851), Zagreb=(77, 728), Revel=(437, 57)
        ),
        lines={
            "1944-04": [
                (523, 55), (522, 78), (516, 95), (530, 142), (538, 165), (563, 188), (565, 215), (560, 235), (552,
                248), (557, 268), (585, 277), (598, 308), (601, 340), (590, 375), (583, 408), (555, 428), (520, 442),
                (470, 440), (430, 430), (403, 440), (402, 460), (417, 490), (408, 518), (417, 545), (413, 580), (425,
                620), (428, 666), (470, 682), (520, 690), (553, 697), (562, 725), (572, 745), (588, 753)
            ],
            "1944-08": [
                (502, 118), (480, 125), (475, 145), (485, 172), (487, 200), (455, 215), (430, 227), (402, 210), (392,
                225), (398, 245), (380, 275), (384, 305), (383, 335), (350, 360), (325, 385), (298, 420), (306, 440),
                (305, 480), (278, 500), (275, 520), (283, 560), (285, 595), (318, 600), (355, 625), (385, 650), (428,
                666), (470, 682), (520, 690), (553, 697), (562, 725), (572, 745), (588, 753)
            ],
        },
    ),
    "atlas430701": dict(
        file="1943-07-01GerWW2BattlefrontAtlas.jpg",
        size=(1263, 1208),
        degree=3,
        towns=dict(
            Leningrad=(914, 141), Moscow=(1115, 271), Smolensk=(1000, 351), VelLuki=(955, 295), Orel=(1108, 398),
            Kharkov=(1158, 516), Voronezh=(1209, 427), Minsk=(898, 406), Riga=(800, 291), Revel=(801, 187),
            Helsinki=(797, 148), Stockholm=(662, 207), Oslo=(504, 174), Copenhagen=(531, 352), Berlin=(550, 487),
            Warsaw=(745, 493), Cologne=(374, 541), Brussels=(310, 535), Hague=(317, 487), Paris=(245, 612),
            Cherbourg=(144, 560), Bordeaux=(131, 763), Marseille=(298, 856), Bern=(376, 712), Munich=(495, 671),
            Vienna=(632, 670), Budapest=(708, 698), Trieste=(556, 776), Milan=(419, 777), Belgrade=(754, 805),
            Bucharest=(926, 800), Odessa=(1037, 691), Sevastopol=(1140, 752), Istanbul=(1029, 926), Sofia=(850, 883),
            Rome=(515, 930), Athens=(885, 1076), London=(200, 488), Edinburgh=(168, 290), Ankara=(1165, 942),
            Palermo=(541, 1092)
        ),
        lines={
            "1943-07": [
                (903, 130), (915, 148), (940, 150), (957, 155), (958, 180), (965, 215), (960, 260), (950, 295), (960,
                308), (990, 315), (1015, 325), (1028, 340), (1058, 350), (1065, 370), (1100, 365), (1128, 375), (1130,
                412), (1095, 430), (1095, 465), (1110, 490), (1145, 492), (1160, 500), (1165, 525), (1180, 543),
                (1225, 543), (1248, 550), (1255, 590), (1262, 610)
            ],
        },
    ),
    "atlas440101": dict(
        file="1944-01-01GerWW2BattlefrontAtlas.jpg",
        size=(1263, 1210),
        degree=3,
        towns=dict(
            Leningrad=(887, 142), Moscow=(1088, 270), Vitebsk=(929, 341), Kharkov=(1132, 517), Voronezh=(1182, 427),
            Minsk=(872, 407), Riga=(774, 292), Revel=(775, 188), Helsinki=(770, 149), Stockholm=(636, 208), Oslo=(478,
            176), Copenhagen=(505, 355), Berlin=(526, 489), Warsaw=(719, 495), Cologne=(349, 544), Brussels=(287,
            538), Hague=(293, 490), Paris=(222, 616), Cherbourg=(121, 564), Bordeaux=(109, 768), Marseille=(277, 860),
            Bern=(353, 715), Munich=(471, 673), Vienna=(608, 671), Budapest=(684, 698), Trieste=(533, 779),
            Milan=(396, 781), Belgrade=(730, 807), Bucharest=(902, 801), Odessa=(1012, 690), Sevastopol=(1115, 749),
            Istanbul=(1005, 925), Sofia=(827, 885), Rome=(493, 934), Athens=(862, 1079), London=(177, 492),
            Edinburgh=(145, 293), Ankara=(1141, 944), Palermo=(519, 1096), Rostov=(1257, 597), Zhitomir=(925, 546),
            KrivoiRog=(1074, 626)
        ),
        lines={
            "1944-01": [
                (877, 150), (895, 152), (918, 157), (930, 175), (935, 215), (930, 260), (918, 290), (906, 315), (912,
                345), (923, 345), (927, 338), (940, 343), (946, 370), (952, 402), (946, 412), (953, 435), (945, 452),
                (930, 458), (940, 495), (930, 515), (912, 517), (909, 548), (925, 562), (945, 570), (955, 582), (980,
                582), (985, 564), (1005, 574), (1045, 570), (1050, 605), (1095, 615), (1115, 614), (1108, 638), (1080,
                665), (1050, 692)
            ],
            "1944-01i": [
                (551, 918), (549, 937), (538, 955), (532, 966)
            ],
        },
    ),
    "atlas450415": dict(
        file="1945-04-15GerWW2BattlefrontAtlas.jpg",
        size=(1236, 1217),
        degree=3,
        towns=dict(
            Edinburgh=(66, 130), Riga=(1192, 111), Kovno=(1196, 264), Konigsberg=(1060, 297), Danzig=(980, 331),
            Stettin=(800, 398), Berlin=(751, 471), Posen=(914, 475), Warsaw=(1099, 474), Lodz=(1029, 514),
            Copenhagen=(715, 230), Hamburg=(590, 385), Bremen=(544, 422), Cologne=(438, 574), Brussels=(325, 564),
            Paris=(206, 705), Cherbourg=(27, 612), London=(126, 484), Hague=(333, 476), Prague=(803, 657),
            Pilsen=(752, 679), Breslau=(915, 576), Cracow=(1059, 645), Brunn=(904, 719), Vienna=(900, 793),
            Budapest=(1035, 842), Munich=(658, 800), Bern=(446, 877), Milan=(524, 995), Trieste=(767, 989),
            Zagreb=(881, 987), Belgrade=(1124, 1035), Marseille=(309, 1138), Bordeaux=(11, 978), Ungvar=(1176, 742),
            Dresden=(758, 589), Leipzig=(695, 562), Nurnberg=(629, 697), Stuttgart=(544, 746), Lyon=(302, 953)
        ),
        lines={
            "1945-04w": [
                (327, 503), (395, 498), (418, 470), (418, 418), (450, 403), (480, 415), (510, 430), (545, 432), (560,
                457), (605, 450), (640, 440), (683, 437), (688, 475), (675, 515), (662, 527), (690, 540), (672, 568),
                (718, 575), (725, 603), (675, 610), (660, 635), (658, 668), (632, 660), (600, 690), (570, 705), (520,
                735), (480, 755), (458, 775), (452, 832)
            ],
            "1945-04e": [
                (803, 365), (792, 450), (803, 490), (812, 530), (830, 555), (870, 572), (890, 586), (918, 592), (940,
                630), (985, 660), (1015, 665), (1025, 690), (1018, 715), (985, 725), (925, 742), (918, 775), (860,
                787), (875, 800), (878, 840), (895, 880), (893, 930), (912, 950), (940, 970), (1008, 985), (1012,
                1045), (985, 1080), (940, 1093), (895, 1085), (870, 1040), (850, 1003), (830, 1030), (828, 1060)
            ],
            "1945-04k": [
                (1160, 105), (1135, 150), (1100, 160), (1072, 178)
            ],
            "1945-04i": [
                (568, 1097), (590, 1092), (612, 1082), (650, 1085), (682, 1062)
            ],
        },
    ),
    "atlas450101": dict(
        file="1945-01-01GerWW2BattlefrontAtlas.jpg",
        size=(1267, 1217),
        degree=3,
        towns=dict(
            Edinburgh=(51, 128), Riga=(1176, 107), Kovno=(1184, 260), Konigsberg=(1043, 294), Tilsit=(1095, 260),
            Danzig=(967, 328), Grodno=(1189, 350), Stettin=(785, 395), Berlin=(737, 469), Posen=(898, 476),
            Warsaw=(1082, 473), Brest=(1209, 486), Lodz=(1012, 516), Copenhagen=(698, 229), Hamburg=(575, 382),
            Bremen=(529, 421), Cologne=(421, 572), Brussels=(309, 561), Paris=(192, 703), London=(110, 482),
            Hague=(318, 474), Prague=(788, 655), Pilsen=(737, 677), Breslau=(899, 575), Cracow=(1041, 643),
            Brunn=(890, 716), Vienna=(885, 792), Budapest=(1020, 840), Munich=(642, 798), Bern=(430, 876), Milan=(510,
            993), Trieste=(751, 987), Zagreb=(866, 983), Belgrade=(1107, 1031), Marseille=(294, 1136), Ungvar=(1160,
            736), Lemberg=(1245, 666), Dresden=(742, 586), Leipzig=(679, 557), Nurnberg=(614, 695), Stuttgart=(528,
            742), Lyon=(287, 952), Venice=(681, 999)
        ),
        lines={
            "1945-01w": [
                (310, 513), (385, 500), (400, 505), (392, 545), (380, 560), (402, 578), (395, 600), (345, 616), (328,
                628), (345, 638), (385, 655), (398, 680), (430, 712), (478, 725), (455, 750), (447, 775), (418, 795),
                (420, 815), (437, 830)
            ],
            "1945-01e": [
                (1072, 250), (1112, 255), (1118, 300), (1138, 330), (1138, 365), (1090, 410), (1083, 470), (1120,
                510), (1132, 550), (1130, 590), (1078, 603), (1075, 630), (1110, 645), (1122, 690), (1118, 750),
                (1080, 757), (1070, 785), (1040, 785), (1000, 798), (990, 830), (975, 875), (935, 905), (922, 945),
                (960, 975), (1020, 1010), (1045, 1040), (1043, 1080), (1055, 1130), (1072, 1165), (1040, 1170), (985,
                1170), (940, 1140), (900, 1110), (830, 1076)
            ],
            "1945-01k": [
                (1140, 105), (1115, 150), (1090, 155), (1058, 170)
            ],
            "1945-01i": [
                (560, 1105), (590, 1095), (610, 1080), (650, 1075), (672, 1068)
            ],
        },
    ),
}

COMMONS = "https://commons.wikimedia.org/wiki/File:"
# by: whose map it is; name: which one, as shown next to it on the page
BY = {
    "מפות ווסט פוינט": {"wp28": "28", "wp29": "29", "wp31": "31", "wp35": "35", "wp41a": "41א", "wp41b": "41ב"},
    "מפות ויקימדיה": {"gdr41": "1941", "gdr42": "1942", "gdr44": "1944"},
    'אטלס צבא ארה"ב': {
        "atlas430701": "1.7.43",
        "atlas440101": "1.1.44",
        "atlas450101": "1.1.45",
        "atlas450415": "15.4.45",
    },
}
SOURCES = {
    k: {"by": by, "name": name, "url": COMMONS + MAPS[k]["file"]}
    for by, maps in BY.items()
    for k, name in maps.items()
    if k in MAPS
}
SOURCES["france"] = {
    "name": "קו ההפרדה בצרפת",
    "url": "https://en.wikipedia.org/wiki/Demarcation_line_(France)",
}

# The demarcation line in France went by these towns; between them it is only approximate.
FRANCE = [
    [46.2, 5.95],  # the Swiss border, near Geneva
    [47.09, 5.49],  # Dole
    [46.78, 4.85],  # Chalon-sur-Saône
    [46.45, 4.12],  # Paray-le-Monial
    [46.48, 3.98],  # Digoin
    [46.57, 3.33],  # Moulins
    [47.22, 2.07],  # Vierzon
    [47.1, 0.9],  # south-east of Tours
    [45.65, 0.16],  # Angoulême
    [44.55, -0.25],  # Langon
    [43.89, -0.5],  # Mont-de-Marsan
    [43.16, -1.24],  # Saint-Jean-Pied-de-Port
]


def basis(p, degree):
    x, y = p[:, 0], p[:, 1]
    return np.stack([x**i * y**j for i in range(degree + 1) for j in range(degree + 1 - i)], 1)


def placer(m):
    """A function from pixels on one map to latitude and longitude."""
    half = np.array(m["size"]) / 2
    names = list(m["towns"])
    while True:
        px = np.array([m["towns"][n] for n in names], float) / half - 1
        real = np.array([TOWNS[n] for n in names])
        coef = np.linalg.lstsq(basis(px, m["degree"]), real, rcond=None)[0]
        off = (basis(px, m["degree"]) @ coef - real) * [111, 111 * np.cos(np.radians(50))]
        km = np.hypot(*off.T)
        worst = km.argmax()
        # a town drawn far from its place on the map is left out
        if len(names) > 14 and km[worst] > max(3.2 * np.median(km), 14):
            names.pop(worst)
            continue
        print(f"{m['file']}: {len(names)} towns, typical error {np.median(km):.0f} km, largest {km[worst]:.0f} km")
        return lambda p: basis(np.array(p, float) / half - 1, m["degree"]) @ coef


LINES = {}
for m in MAPS.values():
    place = placer(m)
    for name, p in m["lines"].items():
        LINES[name] = [[round(a, 3), round(b, 3)] for a, b in place(p).tolist()]


def cut(name, start=None, end=None):
    """The part of a line between two latitudes, for lines that run north to south."""
    return [p for p in LINES[name] if (start is None or p[0] <= start) and (end is None or p[0] >= end)]


# From autumn 1915 to 1917 the line north of Pinsk hardly moved, so its parts come from two maps.
RIGA = cut("1917-01", end=56.0)
NORTH = RIGA + cut("1915-09", start=55.7, end=52.2)
PARTITION = cut("1941-06", start=54.6, end=48.7)


def lines(side, *parts):
    """side: 1 or -1 puts teeth on the left or right of the line, where the front moved to; 0 for none."""
    return [dict(p=p, **({"side": side} if side else {})) for p in parts]


def when(label, src, parts, late=False):
    return {"label": label, "src": src, "lines": parts, **({"late": 1} if late else {})}


L = LINES
france = dict(p=FRANCE, label="קו ההפרדה בצרפת, מיוני 1940")
YEARS = {
    1914: [
        when("26 בספטמבר 1914", ["wp28"], lines(0, L["1914-09"])),
        when("1 בנובמבר 1914", ["wp29"], lines(0, L["1914-11g"], L["1914-11p"]), True),
    ],
    1915: [
        when("1 במאי 1915", ["wp31"], lines(0, L["1915-05"])),
        when("30 בספטמבר 1915", ["wp31", "wp41b"], lines(1, RIGA + cut("1915-09", start=55.7)), True),
    ],
    1916: [
        when("4 ביוני 1916", ["wp31", "wp35"], lines(0, NORTH + L["1916-06s"][1:])),
        when("20 בספטמבר 1916", ["wp35", "wp41b"], lines(0, NORTH) + lines(-1, L["1916-09s"]), True),
    ],
    1917: [
        when("1 בינואר 1917", ["wp41b"], lines(0, L["1917-01"])),
        when("3 באוגוסט 1917", ["wp41b"], lines(1, L["1917-08s"]), True),
    ],
    1918: [
        when("שביתת הנשק, דצמבר 1917", ["wp41a"], lines(0, L["1917-12"])),
        when("גבול הכיבוש, מרץ 1918", ["wp41a"], lines(1, L["1918-03"], L["1918-03n"]), True),
    ],
    1939: [when("קו ההפרדה בפולין, 28 בספטמבר 1939", ["gdr41"], lines(0, PARTITION), True)],
    1940: [
        when("קו ההפרדה בפולין, מספטמבר 1939", ["gdr41"], lines(0, PARTITION)),
        when("", ["france"], [france], True),
    ],
    1941: [
        when("22 ביוני 1941", ["gdr41", "france"], lines(0, L["1941-06"]) + [france]),
        when("5 בדצמבר 1941", ["gdr41"], lines(1, L["1941-12"]), True),
    ],
    1942: [
        when("7 במאי 1942", ["gdr42", "france"], lines(0, L["1942-05"]) + [france]),
        when("18 בנובמבר 1942", ["gdr42"], lines(1, L["1942-11"]), True),
    ],
    1943: [
        when("1 ביולי 1943", ["atlas430701"], lines(0, L["1943-07"])),
        when("1 בינואר 1944", ["atlas440101"], lines(-1, L["1944-01"], L["1944-01i"]), True),
    ],
    1944: [
        when("30 באפריל 1944", ["gdr44"], lines(0, L["1944-04"])),
        when("19 באוגוסט 1944", ["gdr44"], lines(-1, L["1944-08"]), True),
    ],
    1945: [
        when(
            "1 בינואר 1945",
            ["atlas450101"],
            lines(0, L["1945-01e"], L["1945-01w"], L["1945-01i"], L["1945-01k"]),
        ),
        when(
            "15 באפריל 1945",
            ["atlas450415"],
            lines(-1, L["1945-04e"]) + lines(1, L["1945-04w"], L["1945-04i"]) + lines(0, L["1945-04k"]),
            True,
        ),
    ],
}

out = os.path.join(os.path.dirname(__file__), "..", "lib", "fronts.json")
with open(out, "w", encoding="utf-8") as f:
    json.dump({"years": YEARS, "sources": SOURCES}, f, ensure_ascii=False, separators=(",", ":"))
print(os.path.getsize(out) // 1024, "KB")
