"""Landmarks traced on the actual meshes. Coordinates are forward, height, half-width
in hundredths of each creature's longitudinal span, from the back and floor."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Fit:
    length: float
    tint: tuple
    trunk: list
    tail: list
    front: list
    rear: list
    jaw: list
    ears: list
    extra: tuple = ()


FITS = {
    'nibbler_base': Fit(
        .72, (.88, 1.0, .95),
        [(39,29),(49,30),(62,30),(76,32),(86,40),(99,37)],
        [(39,29),(32,33),(31,47),(24,54),(13,51),(9,39),(10,22)],
        [(75,30,7),(76,17,9),(80,3,9),(89,1,10)],
        [(46,30,8),(46,19,11),(39,9,11),(40,3,11),(49,1,11)],
        [(88,37),(98,35)], [(85,47,4),(82,61,6)]),
    'nibbler_mutated': Fit(
        .84, (.88, .96, 1.0),
        [(37,30),(47,31),(61,32),(74,33),(85,37),(99,38)],
        [(37,30),(34,40),(29,49),(19,53),(11,48),(7,36),(10,20)],
        [(74,31,5),(73,18,5),(74,3,5),(82,1,5)],
        [(38,29,8),(40,20,9),(33,11,10),(35,3,11),(42,1,11)],
        [(88,34),(97,28)], [(86,42,5),(83,57,6)],
        ('scythe',[(74,32,9),(67,24,13),(79,25,17),(86,15,20),(84,3,19)])),
    'springheel': Fit(
        1.45, (.82, .97, 1.0),
        [(34,28),(45,23),(58,20),(73,18),(85,20),(99,17)],
        [(34,28),(40,32),(34,42),(25,48),(14,48),(6,42),(2,34)],
        [(74,21,10),(68,11,15),(82,4,13),(92,2,13)],
        [(34,27,13),(44,19,18),(26,11,27),(32,4,26),(41,2,26)],
        [(91,16),(96,10)], [(87,24,5),(77,38,10)]),
    'bulwark': Fit(
        2.65, (.86, .95, 1.0),
        [(32,26),(44,25),(58,26),(75,30),(85,32),(99,32)],
        [(32,26),(25,33),(25,43),(17,49),(10,46),(7,38),(10,30)],
        [(73,33,16),(76,17,22),(81,5,23),(92,2,23)],
        [(36,25,10),(35,15,12),(26,10,12),(25,4,12),(34,2,12)],
        [(91,30),(96,22)], [(85,38,6),(82,53,10)]),
    'gallnut': Fit(
        1.28, (.87, 1.0, .98),
        [(34,24),(45,23),(58,25),(74,28),(85,44),(99,49)],
        [(34,24),(33,34),(32,47),(23,55),(12,54),(7,41),(13,22)],
        [(74,27,6),(74,14,6),(77,3,6),(84,1,6)],
        [(39,23,13),(42,16,14),(35,9,14),(38,3,13),(45,1,13)],
        [(90,45),(96,39)], [(86,51,5),(80,65,8)],
        ('pouch',[(87,43,6),(89,36,10)])),
    'matriarch': Fit(
        6.0, (1.0, .96, .94),
        [(38,24),(47,23),(55,28),(65,36),(77,39),(92,36)],
        [(38,24),(34,33),(33,48),(24,53),(13,52),(6,42),(12,31)],
        [(65,34,14),(80,27,30),(87,22,39),(95,12,42)],
        [(44,22,16),(50,15,21),(36,6,23),(40,3,23),(52,2,23)],
        [(83,35),(89,29)], [(81,42,6),(77,51,10)]),
}


def skeleton(fit):
    bones = {}

    def chain(parent, labels, points, side='', sign=1):
        def xyz(point):
            f, h, *width = point
            return (sign * width[0] if width else 0, 50-f, h)
        for label, a, b in zip(labels, points[:-1], points[1:], strict=True):
            key = label + side
            bones[key] = (parent, xyz(a), xyz(b))
            parent = key

    chain(None, ['root'], [(50,0),(50,6)])
    chain('root', ['pelvis','spine','chest','neck','head'], fit.trunk)
    chain('head', ['jaw'], fit.jaw)
    chain('pelvis', [f'tail_{i:02}' for i in range(1,7)], fit.tail)
    for side, sign in [('.L',1),('.R',-1)]:
        chain('chest', ['upper_arm','forearm','hand'], fit.front, side, sign)
        chain('pelvis', ['thigh','shin','hock','foot'], fit.rear, side, sign)
        chain('head', ['ear'], fit.ears, side, sign)
        if fit.extra:
            label, pts = fit.extra
            chain('head' if label=='pouch' else 'chest',
                  [f'{label}_{i+1}' for i in range(len(pts)-1)], pts, side, sign)
    return bones
