"""Manual image-space checks in the 960 by 540 rooftop sequence.

Each key names the offset from 74.20 s at 25 fps. These are image
observations, not geographic coordinates. Take extra care near tree
occlusion and at the edge of the frame. No source pixels are included.
"""
# Bottom of the sloped glass, read from left to right across the frame.
SILL={
    0:[330,333,336,339,340],
    7:[338,348,358,367,373],
    10:[340,361,373,385,391],
    13:[334,367,381,397,404],
    18:[332,369,390,403,413],
    22:[319,369,414,433,443],
    24:[304,363,409,430,441],
    28:[300,350,404,445,458],
    32:[296,337,381,430,451],
    42:[296,334,377,411,435],
    55:[295,333,372,407,428],
    63:[294,332,370,406,425],
    72:[294,333,368,407,426],
}
SILL_X=(600,700,800,900,950)
# Kink on the high clerestory line. The point at frame 32 is ambiguous.
APEX=[(23,634,188),(24,639,185),(28,656,170),(29,662,166),
      (32,665,157),(35,682,152),(42,700,141),(49,713,130),
      (55,728,119),(61,750,109),(63,761,106)]
# The line separating the patterned return from the upper pane.
UPPER={
    23:[176,168,159,147,143,136],
    29:[153,142,131,118,104,92],
    35:[146,132,112,92,78,67],
    42:[141,120,100,82,64,49],
    49:[137,117,95,76,59,45],
    55:[130,107,87,69,50,35],
    61:[120,109,85,64,48,30],
}
UPPER_X=(700,750,800,850,900,950)
# Lower edge is frequently doubled by reflections of the bridge or
# crests of the louvres beyond it. Use high obliques for review only.
LOWER={
    0:[247,254,262,274,281,289,296],
    7:[231,236,239,243,247,250,254],
    10:[224,225,227,230,233,235,239],
    13:[214,215,216,216,216,216,217],
    16:[206,205,202,200,198,195,193],
    18:[205,199,195,192,189,185,182],
    23:[188,182,177,173,170,167,162],
    29:[168,168,160,154,152,149,148],
    35:[176,153,148,141,140,135,136],
    42:[193,142,139,134,127,123,118],
    49:[197,147,129,121,113,108,103],
    55:[210,164,117,114,107,101,96],
    61:[220,170,109,109,107,105,102],
}
LOWER_X=(650,700,750,800,850,900,950)
# Small box between the lawn and the glazing. Visible in F, status after
# landscaping uncertain. The last three ground contacts leave the frame.
BOX=[
    (25,630,316,629,340),(27,647,319,650,347),
    (29,672,324,675,354),(31,707,333,709,370),
    (35,743,342,744,389),(39,777,352,778,410),
    (42,812,362,None,None),(44,837,368,None,None),
    (46,851,375,None,None)]
