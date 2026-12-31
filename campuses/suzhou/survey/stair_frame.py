"""Optional reconstruction of a temporary installation at the south stair.

Only the two named Nanyong prototypes change. Local x is east before the
campus rotation and d = -y. See stair_measure.py for the F controls.
"""
import numpy as np

SCENE="b9fd9f7a58e9f74a1d08035daf5f1b8f41930e329c080605f7cbb7a0c75e03c9"
MODEL="21abbf0f33be906699c2361fd79950b6733a307fb2f3c88fc44bf36b3f6b0e53"
KEYS=('stand_letters','stand_tiles')
TIMES=np.array([69.,69.36,69.72,70.,70.36,71.,72.])
# A15 uses the survey convention of focal length in pixels, optical centre
# in pixels, then roll in radians. Native gate is 1080 x 769.
A15=(-3.007993021,-161.97417337,1.430253177,53.234751915,-.000327583,
     482.661199578,510.717315093,673.720883747,-.000519499)
# x, y, z, azimuth, elevation, f in pixels at 960 x 540, roll in degrees
CAMERAS=np.array([
    [0.4812206,-163.4098218,2.1247565,94.109391,13.6484651,304.6812417,0.5083451],
    [0.5009627,-162.0049551,2.1738518,94.9175196,13.7282118,305.5082263,0.9598716],
    [0.5242783,-160.4390035,2.4655097,95.5531401,13.8315458,306.7372544,1.2231739],
    [0.5241196,-159.200314,2.7571641,95.9987578,13.8967153,307.7886393,1.3534364],
    [0.5662483,-157.6340795,2.9392229,96.4597806,13.8210731,308.927485,1.5769115],
    [0.3660481,-155.5376002,3.3904634,97.2531223,13.5502138,310.555448,2.1467665],
    [0.2444883,-151.2562639,3.6764262,97.0415512,13.1671915,311.9596233,2.0003256]])

FACES=np.array([162.59,159.48,156.31,152.95,149.41,145.81,142.36,138.64,134.21])
NOSES=(FACES[:,None]+.454*(1.5-np.arange(4))).ravel()
RISE=5.435/36
# Board centre x, d, length, height of the horizontal plate's centre.
BEFORE=np.array([
    [-4.031,157.807,5.481,8*RISE+.487],
    [ 4.982,154.647,5.449,12*RISE+.487],
    [-4.595,148.330,4.485,20*RISE+.487],
    [ 4.924,144.462,4.475,24*RISE+.487]])
AFTER=np.array([
    [-1.8873405,157.8786329,5.3006797,1.5911252],
    [3.8223683,154.5491419,5.6541235,2.1326667],
    [-3.5092356,151.969,3.4423932,2.7365556],
    [1.5883501,147.2649644,3.6480475,3.3404444]])


def require(ok,why):
    if not ok:
        raise ValueError(why)


def base(d):
    return RISE*np.count_nonzero(d<=NOSES)


def placards(original):
    """Separate the rigid plates and glyphs from the three telescoping posts.

    The clamp and the sole remain on the original centreline of each post.
    No glyph outlines or texture pixels are sampled from reference imagery.
    """
    v=original.astype('f8')
    assigned=np.zeros(len(v),int)
    for old,new in zip(BEFORE,AFTER):
        x,d,w,h=old
        a,b,length,z=new
        mask=abs(original[:,1]+d)<.24
        assigned[mask]+=1
        require(mask.any() and np.min(abs(NOSES-b))>.24,'bad landing')
        pts=v[mask]
        require(abs(pts[:,2].min()-base(d))<2e-6,'old contact')
        pts[:,0]=a+(pts[:,0]-x)*(length/w)
        pts[:,1]+=d-b
        # Hold the 32 mm feet and 97 mm plate fixed in section. Shorten
        # the stems below the plate. The scale of the relief is estimated.
        low=pts[:,2]<base(d)+.035
        high=pts[:,2]>h+.015
        pts[:,2]=np.where(low,pts[:,2]+base(b)-base(d),
                  np.where(high,z+.0485+(pts[:,2]-h-.0485)*min(length/w,.92),
                           pts[:,2]+z-h))
        require(abs(pts[:,2].min()-base(b))<2e-6,'new contact')
        v[mask]=pts
    require((assigned==1).all(),'board partition')
    return v.astype('<f4')


def lateral(j,side):
    """Base locations of the illuminated inserts, zero-indexed."""
    if side==0:
        return .54622+.406*(-1 if j%2 else 1) if j<17 else .358*(-1 if j%2 else 1)
    return .54622+side*5.208


def moved(j,side):
    """Alternating illuminated inserts in the fronts of the risers.

    On row 12-15 the eastern lamps have too few secure correspondences.
    Leave that side at the original position. Rows counted from zero.
    """
    if side==0 and 16<=j<=23:
        return .16 if j%2 else -.16
    if side and 4<=j<8:
        return ((-2.27,-1.91) if side<0 else (3.94,3.58))[j%2]
    if side and 8<=j<12:
        return ((-2.93,-2.59) if side<0 else (4.45,4.11))[j%2]
    if side<0 and 12<=j<16:
        return (-3.05,-2.73)[j%2]
    return lateral(j,side)


def inserts(original):
    """Translate the paired bezel and light prism. Do not move the stone."""
    v=original.copy()
    touched=np.zeros(len(v),int)
    for j in range(4,24):
        for side in (-1,0,1):
            x=lateral(j,side)
            X=moved(j,side)
            if x==X:
                continue
            mask=((abs(original[:,0]-x)<.1) &
                  (abs(original[:,1]+NOSES[j]+.022)<.023) &
                  (abs(original[:,2]-((j+1)*RISE-.075))<.054))
            require(mask.sum()==16,'lamp pair '+str((j,side,mask.sum())))
            touched[mask]+=1
            v[mask,0]+=X-x
    require(touched.max()==1 and touched.sum()==28*16,'insert count')
    return v


PATCH={KEYS[0]:placards,KEYS[1]:inserts}
