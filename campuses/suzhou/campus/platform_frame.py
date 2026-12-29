"""Lab public platforms, coordinates relative to the surveyed library."""
from library_frame import CENTER,MEZZ,DECK
from civic import xyz

# Inner x, signed width, south y, depth, upper edge, grille height.
# Signs reflect which bank of the lawn the building is on.
SCREENS={
    17:(60.314,70.467,-33.773,18.813,27.254,4.696),
    18:(61.515,68.501,4.945,22.549,28.454,5.086),
    19:(-59.272,-49.938,-35.565,19.051,27.189,4.671),
    20:(-61.772,-48.003,26.906,23.146,28.871,5.025)}
END={17:-23.7,18:21.242,19:-23.7,20:32.477}
HALL={-1:-65.23,1:65.798}
LEVELS=(MEZZ,DECK)


def envelope(n):
    x,w,y,d,h,b=SCREENS[n]
    k=1 if n<19 else -1
    return x-k*1.36,x+w+k*.733,y-1.731,y+d+1.731,h-b,k


def views(s):
    for k,label,a,b,lens in [
        ('StudyAir','科研平台 · 北望书院',(-76.386,-153.21,90.53),(1.,13.23,11.907),22.48),
        ('StudyFlight','科研平台 · 西北鸟瞰',(-131.47,82.45,68.38),(-10.8,-13.73,8.24),21.33),
        ('StudyStreet','科研平台 · 西A廊下',(-54.113,-46.236,1.669),(-50.625,-24.16,5.148),23.35),
        ('StudyOver','科研平台 · 东平台回廊',(65.798,-6.039,MEZZ+1.63),(65.798,2.927,MEZZ+1.21),19.93),
        ('StudyWest','科研平台 · 西北转角',(-54.644,29.72,MEZZ+1.63),(-40.113,23.701,MEZZ+1.49),20.47),
        ('StudyUnder','科研平台 · 西北连廊底部',(-52.043,17.61,1.667),(-50.88,30.56,3.541),24.3),
        ('StudyRoom','科研平台 · 西北连廊内',(-55.77,30.13,MEZZ+1.62),(-47.83,28.54,MEZZ+1.93),25.2),
        ('StudyTop','科研平台 · 西南桥顶',(-45.638,-22.726,DECK+1.63),(-54.014,-23.93,DECK+2.493),24.178),
        ('StudyGlass','科研平台 · 东南桥上',(44.322,-23.268,MEZZ+1.63),(57.982,-23.627,MEZZ+1.712),19.229),
        ('StudyTurn','科研平台 · 北廊',(-65.23,35.811,DECK+1.63),(-65.23,21.986,DECK+1.12),23.96)]:
        s.camera(k,label,xyz(CENTER,*a),xyz(CENTER,*b),lens)
