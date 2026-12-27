"""South gate tablet datums in the local entrance frame (metres).

Only proportional placement is estimated. Don't stretch individual characters
or substitute a typeset line. See registration/entry.py, surface_fit().
"""
PITCH = 6.52794
WIDTH = 2.49502
HIGH = 2.40660
TILT = .26115
FRONT = -1.61397
REAR = .50343
WALL = -.28334,1.06334
CAP = 1.53882

# One common scale and four anchors from registration/gilding.py.
# RAISED names the old plane used to rectify the source image. The lip
# and bed now both use scene coordinates relative to that datum.
SIZE = 1.823335
RAISED = .02113     # displacement in Y from the inclined datum
DEPTH = .044        # includes concealed overlap with the hammered face
BASE = (1.400506,1.373316,1.389378,1.389185)
X = (-.021910,-.028556,.027399,-.050050)
