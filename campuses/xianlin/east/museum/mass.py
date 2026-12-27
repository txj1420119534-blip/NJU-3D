"""Local metres in the survey-01 variant. Ground here is z=0."""
ANCHOR = (269.2827326275364, 43.22076917788359)
YAW = .3158255750403083
PAD = -.057

WEST, EAST = -76.5, 3.45
WALL, NORTH = -7., 36.6
RISE, TOP = 5.42, 22.24
REVEAL, DEPTH = 1.48, 5.35
TOE = -99.0
LEFT, RIGHT = 15., 70.
SOUTH, RETURN1, RETURN2 = -30., -4., 14.
ABUT = 55.2
LOW, HOTEL = 9.25, 39.25


def marks():
    return dict(
        screen_N=(WEST, NORTH, TOP), screen_S=(WEST, WALL, TOP),
        screen_Nfoot=(WEST, NORTH, RISE), inner_S=(WEST, WALL+REVEAL, TOP-1.17),
        starSE=(EAST, WALL, TOP), annex_SW=(WEST, SOUTH, RISE),
        hotelNW=(LEFT, NORTH, HOTEL), hotelSW=(LEFT, SOUTH, HOTEL),
        hotelNE=(RIGHT, NORTH, HOTEL), hotelSE=(RIGHT, SOUTH, HOTEL),
        courtNW=(LEFT, RETURN2, HOTEL), courtSW=(LEFT, RETURN1, HOTEL),
        court_N=(ABUT, RETURN2, HOTEL), court_S=(ABUT, RETURN1, HOTEL),
        hotel_sill=(RIGHT, SOUTH, LOW))


def previous():
    return dict(
        screen_N=(-66.66, 33.86, 22.16), screen_S=(-66.66, -8.62, 22.16),
        screen_Nfoot=(-66.66, 33.86, 5.36), inner_S=(-66.66, -7.18, 20.79),
        starSE=(15., -8.58, 21.42), annex_SW=(-69.09, -34.49, 5.38),
        hotelNW=(15., 34., 39.27), hotelSW=(15., -34., 39.27),
        hotelNE=(69., 34., 39.27), hotelSE=(69., -34., 39.27),
        courtNW=(15., 11., 39.27), courtSW=(15., -11., 39.27), court_N=(49.16, 11., 39.29),
        court_S=(49.16, -11., 39.29), hotel_sill=(69., -34., 7.97))
