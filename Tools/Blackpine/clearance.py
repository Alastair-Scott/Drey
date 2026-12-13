"""Shared dimensions and special spawn sites for the offline and editor checks."""

# Radius and half-height in centimetres. Pre-turn Nibblers use the Squirrel profile.
capsules = {
    'Squirrel': (18,24), 'Nibbler': (18.9,25.2),
    'Springheel': (37.4,45.1), 'Gallnut': (54,96.75),
    'Bulwark': (79.95,95.94), 'Matriarch': (245,327.25),
}


def heavy_sites(plan, scene):
    for wave in plan['waves']:
        name = wave['id']
        kind = wave.get('heavy')
        if kind == 'Matriarch':
            x,y,_ = scene['markers']['Matriarch']
            yield name,kind,(x,y,7)
            yield name+' alternate',kind,(x,y-11,7.09)
        elif kind:
            yield name,kind,plan['groups'][wave['groups'][0]][0]
        for order in wave.get('additionalSpecials',[]):
            feet = plan['groups'][order['group']][order['index']]
            yield name+' +'+str(order['second']),order['kind'],feet
