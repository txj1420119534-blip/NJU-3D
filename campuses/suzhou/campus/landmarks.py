"""High priority buildings for west-campus and lakeside assemblies."""


def library(s,park):
    from library import build as reading_rooms
    reading_rooms(s,park)


def tower(s,park):
    import office
    office.build(s,park)


def build(s,park):
    library(s,park)
    tower(s,park)
    import auditorium
    auditorium.build(s,park)
