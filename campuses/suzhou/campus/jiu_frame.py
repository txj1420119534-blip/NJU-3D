"""Eastern reach of #59, M1's 1500-pixel index, metres in the scene.

OSM waterway centreline 896837763 and surroundings © OpenStreetMap
contributors, ODbL 1.0. Contains modified Copernicus Sentinel data (2026).
See survey/NOTICE.txt and notes/jiu-01.md. Narrow reaches use the campus
maps, the open confluence uses the July-November green/NIR transition.
"""
from geometry import mapxy

# North edge of the branch past the east gate, then the far bank. The
# south-facing green point between the two arms is retained, including its
# shallow indentation towards the main channel.
NORTH=[
    (969.4,341.6),(1009.1,362.7),(1025.4,391.1),(1047.3,443.2),
    (1068.3,458.9),(1102.7,467.3),(1124.7,490.7),(1146.3,501.7),
    (1170.3,493.3),(1218.1,474.1),(1230.4,451.4),(1263.4,429.5),
    (1276.7,410.6),(1270.8,354.6),(1279.6,353.8),(1295.7,384.3),
    (1323.2,401.2),(1353.3,409.4),(1380.2,384.1),(1428.8,353.6)]
# Opposite, under Lüdao. Keep the existing context outside the zoom area.
EAST=[
    (1454.8,492.5),(1398.1,458.2),(1343.8,463.3),(1295.6,480.3),
    (1245.6,515.2),(1208.8,554.1),(1217.6,601.4),(1232.4,619.1),
    (1260.2,641.3),(1292.8,662.1),(1307.2,694.6),(1311.4,721.1),
    (1332.5,762.8),(1343.2,789.7)]
# Return north past Science and Innovation, Zhi and the track. Widen
# where the canopy hides the wetted edge. The narrow tail is provisional.
WEST=[
    (1314.1,759.1),(1296.7,722.4),(1291.8,694.1),(1281.9,671.7),
    (1253.2,652.7),(1220.2,624.3),(1202.7,602.4),(1184.3,587.2),
    (1157.4,573.4),(1129.6,557.2),(1094.6,540.4),(1080.2,512.7),
    (1059.1,478.9),(1040.4,455.8),(1013.6,406.1),(999.8,376.1)]


def shoreline(ne,e,west,context,tail):
    from terrain import pts
    # Draw the 0.3 km narrow channel once. Keep only the downstream
    # part of the contextual OSM ditch in surroundings.water_extension.
    return (pts(ne[:7]+NORTH)+context[3:10]+pts(EAST+e[-3:])+tail+
            pts(west[:3]+WEST+west[14:]))


def tributary(f):
    return [mapxy(1346.,816.),mapxy(1378.,901.),mapxy(1396.,970.),*f['p'][7:]]
