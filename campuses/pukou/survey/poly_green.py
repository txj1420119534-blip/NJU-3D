"""Provisional canopy envelopes at the head of the central crossing.

The four crowns behind the red roof are also read in 3_f. There is no
species survey or measured planting plan. Heights above local site grade.
"""
import poly_site as a


# Local u, v, height, azimuth (radians relative to campus), crown form.
PRIOR=[(-15.764,23.766,11.105,.673),(-7.476,32.129,11.232,1.683),
       (1.733,32.664,8.415,-1.315),(16.307,31.923,8.883,-.673)]
REAR=[(-16.1158,23.9576,11.2981,-.4641,0),
      (-7.3846,31.9148,11.3864,2.0691,1),
      (2.1394,32.5588,8.9978,-1.9365,2),
      (16.3644,31.7099,9.1995,.2427,3)]
PITS=[(x,y) for x,y,*_ in REAR[1:]]
BED=.719
Z=[(282.,226.),(414.,168.),(547.,191.),(741.,181.)]
G=[(347.,125.),(445.,98.),(573.,122.),(792.,117.)]
# Maintain the entrance opening while keeping both oblique views shaded.
SIDE=[("broad",-19.73,-7.933,11.558),("broad",-13.471,-6.766,10.811),
      ("high",-7.739,-10.741,12.447),("broad",-24.438,-6.977,9.468),
      ("broad",10.313,-6.895,8.222),("broad",16.423,-9.621,9.023),
      ("high",21.681,-7.265,13.16),("broad",24.115,-11.528,8.272),
      ("high",25.549,-1.945,7.733),("young",25.281,6.532,4.272),
      ("young",25.281,12.271,4.004),("high",25.472,17.861,7.882),
      ("broad",23.715,22.572,6.109),("young",15.251,22.035,6.018),
      ("young",-26.189,6.027,5.754),("young",-26.205,12.268,5.815),
      ("high",-26.471,18.547,10.064),("broad",-23.728,22.765,6.274),
      ("high",-26.153,-.486,10.588),("young",-26.134,36.646,5.234)]
