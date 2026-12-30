"""Winter canopy at the paths between 3, 3-03 and 3-05.

Side positions are surveyed in the local avenue frame before rotation.
The two levels of the raised beds are distinct. Never drape their trees
on the old hill underneath. Spacing behind the visible trunks is inferred.
"""

KEY="gymgrove"
# The south-east edge of the parking island has two palms. Both are
# visible from the west stand. See fan_fit for the optical readings.
PAIR=((-370.330196,200.918312,1.051398),(-370.113959,203.860950,1.174835))
FLOWER=(-371.544,198.713,-367.902,206.183)
SOIL,RIM=3.652,3.7
# White trunks in order from nearest to farthest on 3-03_f.
FRONT=((-393.031,171.832),(-396.676,176.068),(-400.071,180.165),
       (-402.968,183.829),(-406.054,187.609),(-409.161,191.361),
       (-411.806,194.483),(-414.29,197.423),(-418.255,202.314),
       (-419.84,203.631))
CLIPS=((-394.704,173.769),(-398.321,177.987),(-401.832,182.481),(-404.444,185.655),
       (-407.829,189.763),(-410.42,192.792),(-413.124,195.987),(-415.952,199.473))
# Training square. Three palms are beside the paved edge. The last
# two lie either side of the strip leading out from the monkey bars.
PALM=((-381.739,151.493),(-381.634,154.611),(-381.711,158.253),
      (-386.689,163.123),(-388.267,165.506))
# 3-03 sensor registration at the first lamp. Keep the historical
# 3-03 pose and the P21 fit in vault.py for side-by-side checks.
EYE=(-368.777992,-165.743016,5.026518,-31.712842,-2.077475,-.385871)
LAMP=(-363.19124,167.49584)
HEIGHT=3.77796
BARK=((-362.05,172.24),(-362.19,176.31))
BUSH=((-361.51,169.58),(-361.53,173.84),(-361.097,179.739))
TWIG=((-393.03,185.16),(-396.52,189.97),(-395.16,190.68),
      (-383.029,180.923),(-388.41,186.89))
LOW=.167


def row():
    # x, y, form, size, surface in the model.
    for i,(x,y) in enumerate(FRONT):
        yield x,y,"green",(.981,1.147,1.046,1.008,1.111)[i%5],"verge"
    for i,(x,y) in enumerate(CLIPS):
        yield x,y,"clip",(.691,.684,.617,.694)[i%4],"verge"
    for i,(x,y) in enumerate(PALM):
        yield x,y,"palm",(.936,1.164,.932,.904,.943)[i],"edge" if i<3 else "verge"
    for x,y,size in ((-380.524,135.132,.973),(-380.761,157.987,1.132),
                     (-384.782,162.93,1.18),(-389.62,168.029,.868)):
        yield x,y,"green",size,"earth" if y<138. else ("edge" if y<160. else "verge")
    for x,y,size in ((-380.588,142.532,.714),(-380.634,153.164,.619),
                     (-385.458,164.517,.636),(-390.529,169.178,.588)):
        yield x,y,"clip",size,"edge" if y<160. else "verge"
    # Sparse young trees between the larger rocks and the straight lane.
    for i,(x,y) in enumerate(TWIG):
        yield x,y,"twig",(1.226,.859,1.108,1.123,.991)[i],"isle" if i==3 else "earth"
    for x,y,size in ((-380.13,182.711,.628),(-385.074,191.043,.689),
                     (-373.784,194.871,.517),(-387.293,197.232,.68)):
        yield x,y,"clip",size,"isle" if x>-383.5 else "earth"
    # Shade trees around the gym and the open strip at the parking lot.
    for i,(x,y) in enumerate(((-404.18,178.114),(-407.698,181.329),(-413.563,187.07),
              (-413.572,176.289),(-412.214,182.311),(-414.371,185.716),
              (-417.442,190.218),(-417.113,177.417),(-418.665,181.67),
              (-418.578,186.132),(-419.34,195.735),(-419.827,199.912))):
        yield x,y,"green",(.924,.894,1.076,.972)[i%4],"earth"
    for i,x in enumerate((-417.59,-415.71,-413.61,-411.164,-409.53,-407.926,
                          -405.63,-403.214,-400.594,-393.94,-391.67,-389.63)):
        yield x,165.142+(.285,-.128,.18,.711)[i%4],"bush",(.914,1.331,1.122,1.203)[i%4],(
            "verge" if i==11 else "earth")
    # Raised beds across the trackside path.
    yield *LAMP,"lamp",1.,"low"
    for i,(x,y) in enumerate(BARK):
        yield x,y,"trunk",(.771,.816)[i],"low"
    for i,(x,y) in enumerate(BUSH):
        yield x,y,"clip",(.46,.74,.545)[i],"low"
    for x,y,size in ((-357.704,170.114,.718),(-357.918,176.303,.549),(-358.831,179.73,.646)):
        yield x,y,"bush",size,"high"
    for x,y,size in ((-355.974,171.18,1.081),(-357.099,179.105,.911),
                     (-356.64,175.721,1.001)):
        yield x,y,"trunk",size,"high"
    for i,(x,y) in enumerate(((-361.38,161.84),(-361.58,156.74),(-361.615,151.536),
                              (-361.798,143.69),(-361.76,138.01),(-361.841,135.097))):
        yield x,y,"green" if i%2==0 else "trunk",(.779,.863,.945)[i%3],"low"
    for x,y in ((-357.26,162.106),(-357.64,158.07),(-356.042,157.61),
                (-356.157,150.342),(-357.772,144.35),(-356.214,135.07),
                (-358.415,187.227),(-356.532,189.59)):
        yield x,y,"trunk",.968,"high"
    for i,(x,y) in enumerate(((-358.32,139.411),(-357.207,155.74),(-357.38,153.641),
                   (-357.374,160.31),(-356.193,143.643),(-358.672,188.849))):
        yield x,y,"bush",(.619,.733,.655)[i%3],"high"
    for i,(x,y) in enumerate(((-362.17,141.28),(-361.801,153.462),(-361.669,158.873),
                              (-361.422,185.72),(-361.656,188.932))):
        yield x,y,"clip",(.679,.592,.614)[i%3],"low"
    for x,y in ((-361.441,186.711),(-361.362,190.423)):
        yield x,y,"green",1.139,"low"
    for i,(x,y) in enumerate(((-360.646,195.106),(-358.228,193.278),(-359.062,198.843),
             (-358.416,228.821),(-360.329,200.683),(-361.38,223.552),(-357.969,232.741),
             (-361.8,232.163),(-360.173,217.901),(-358.913,221.01))):
        yield x,y,"trunk" if i in (1,2,4,7,8,9) else "green",(.962,1.079,1.026)[i%3],"earth"
    # Indicative grouping around the open corner beyond the first
    # mat. Do not fill the break through which the bars are visible.
    yield -381.362,129.196,"green",1.126,"earth"
    yield -383.695,127.881,"bush",.836,"earth"
    yield -390.178,126.733,"trunk",.919,"earth"
    yield -395.541,128.082,"trunk",1.17,"earth"
    yield -398.545,123.755,"twig",1.049,"earth"
    yield -404.277,128.244,"trunk",1.022,"earth"
    yield -408.433,126.257,"trunk",.988,"earth"
    # Fourth fan seen behind the first hedge in the 3-03 left panel.
    yield -381.741,143.186,"palm",.934,"edge"
    import stand_trees
    yield from stand_trees.trees()


def replace(x,y):
    return ((-421.6<x< -354.63 and 133.<y<206.) or
            (-363.82<x< -349.01 and 192.<y<287.) or
            (-420.<x< -371. and 123.<y<=133.))
