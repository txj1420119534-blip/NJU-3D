"""Refit the three photo cameras with the data Python, without accessing originals.

Each row uses local metre coordinates followed by an approximate pixel centre
on a scaled full-frame copy (origin at upper left, y down). The reference
points are hand-picked and partly inferred. Fit error is not a survey error.
See the sources, dates and filenames in notes/north-study-03.md.
"""
from math import cos, sin

import numpy as np
from scipy.optimize import least_squares


# Review width, height, focal prior for a horizontal 36 mm gate and landmarks.
PHOTOS = {
    'winter':(822,462,25.5,[
        (-28.05,0,18.915,153,151),(28.05,0,18.915,649,229),
        (0,-6.70,32.225,470,54),(0,-10.59,27.82,490,77),
        (-6.43,-13.13,26.16,435,80),(6.43,-13.13,26.16,570,97),(-6.43,-.27,26.16,383,121),
        (-5.1,-11.8,24.9,445,100),(5.1,-11.8,24.9,545,121),(-5.1,-1.6,24.9,402,138),
        (-2.8,-12.43,21.2,472,136),(2.8,-12.43,21.2,528,146),
        (0,-11.74,19,498,168),(0,-11.74,13.2,498,235)]),
    'autumn':(706,469,24,[
        (-28.05,0,18.915,194,184),(28.05,0,18.915,520,230),
        (0,-6.7,32.225,409,112),(0,-10.59,27.82,424,126),
        (-6.43,-13.13,26.16,395,131),(6.43,-13.13,26.16,481,139),(-6.43,-.27,26.16,347,159),
        (-5.1,-11.8,24.9,403,146),(5.1,-11.8,24.9,465,157),(-5.1,-1.6,24.9,359,173)]),
    'axis':(310,469,77,[
        (0,-10.59,27.82,154,30),(-6.43,-13.13,26.16,67,30),(6.43,-13.13,26.16,242,30),
        (-5.1,-11.8,24.9,83,56),(5.1,-11.8,24.9,225,56),
        (0,-11.8,19,155,127),(0,-11.8,1.065,156,391),
        (-9,-11.4,10.83,25,244),(9,-11.4,10.83,288,244)])
}


def fit(name):
    width, height, focal, landmarks = PHOTOS[name]
    points = np.asarray(landmarks)

    def residual(params):
        x, y, z, yaw, pitch, roll, lens = params
        right = np.array([cos(yaw), -sin(yaw), 0])
        forward = np.array([sin(yaw)*cos(pitch), cos(yaw)*cos(pitch), sin(pitch)])
        up = np.cross(right, forward)
        offset = points[:, :3]-[x, y, z]
        uv = offset @ np.stack([right, up]).T / (offset @ forward)[:, None]
        u, v = (uv*lens*width/36).T
        screen = np.stack([width/2+u*cos(roll)-v*sin(roll),
                           height/2-u*sin(roll)-v*cos(roll)], axis=1)
        # Soft priors on equivalent lens and an eye-level viewpoint.
        return np.r_[(screen-points[:, 3:]).ravel(), (lens-focal)*1.1, (z-1.6)*12]

    guess = ([0, -58, 1.6, 0, .27, 0, focal] if name=='axis'
             else [-22, -60, 1.6, .31, .23, 0, focal])
    result = least_squares(residual, guess, loss='soft_l1', f_scale=3,
                           bounds=([-80, -115, .2, -1.3, -.1, -.25, 15],
                                   [10, -20, 3, 1.3, .85, .25, 110]))
    if not result.success:
        raise RuntimeError(result.message)
    rms = np.sqrt(np.mean(residual(result.x)[:-2]**2))
    return result.x.round(5).tolist(), round(float(rms), 3)


if __name__=='__main__':
    for shot in PHOTOS:
        params, error = fit(shot)
        print(shot, params, 'RMS per coordinate (px)', error)
