"""Nanyong: move through real door reveals and verify the adjacent solids."""


def cases(track):
    out=[]
    def both(name,points,free=False,stop=False):
        for suffix,order in [('',points),('_back',points[::-1])]:
            case=track(name+suffix,[(x,y,0.) for x,y in order],stop)
            if free:case['stepFree']=True
            out.append(case)

    # Walk through each angled reveal on its normal. On a straight X=-5.82
    # line the .385 m patch clips the trailing jamb by about one centimetre.
    through=[(-5.67,-68.19),(-5.99,-69.33),(-5.97,-84.06),(-5.68,-85.57)]
    both('moon_gate',[(-5.82,-63.24),*through,(-5.82,-89.61)],True)
    both('moon_corner',[(-18.08,-67.),(-5.82,-67.),*through,(-5.82,-88.67),
                        (1.31,-88.67),(1.31,-99.82),(13.73,-99.82)],True)
    both('moon_glass',[(-7.81,-67.28),(-7.81,-89.45)])
    both('moon_aisle',[(-1.18,-61.67),(-1.18,-74.44),(-2.17,-77.1),
                       (-2.17,-79.6),(-.24,-79.6),(-.24,-89.5)])
    both('moon_jamb',[(-6.86,-67.44),(-6.86,-70.01)],stop=True)
    both('moon_panel',[(-5.32,-77.81),(-2.55,-77.81)],stop=True)
    both('moon_window',[(-7.43,-74.91),(-9.37,-74.91)],stop=True)
    both('moon_seat',[(1.31,-78.25),(5.61,-78.25)],stop=True)
    both('moon_skew',[(-5.82,-67.68),(-5.82,-86.18)],True,True)
    both('red_screen',[(0.,-113.72),(0.,-125.12)],stop=True)
    both('glass_pier',[(1.31,-113.7),(8.16,-113.7)],True,True)
    both('hall_lobby',[(1.31,-99.82),(1.31,-112.12),(8.16,-112.12),(8.16,-124.9),
                       (0.,-124.9),(0.,-129.14)],True)
    return out
