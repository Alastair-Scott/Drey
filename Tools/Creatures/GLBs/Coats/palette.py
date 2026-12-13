"""Shared inputs for UE material graphs and offline Blender lighting checks."""
forms = {'Mutant':'nibbler_mutated', 'Springheel':'springheel', 'Gallnut':'gallnut', 'Bulwark':'bulwark'}
# Per-form red-to-russet feather, matte surface feather, strength and linear grey response.
coat = {
    'Mutant':     ((.025,.155), (.60,.755), .93, (.81,.83,.88)),
    'Springheel': ((.070,.185), (.58,.785), .94, (.76,.80,.85)),
    'Gallnut':    ((.030,.155), (.59,.765), .94, (.75,.78,.83)),
    'Bulwark':    ((.025,.170), (.59,.735), .91, (.82,.85,.89)),
}
chroma = (.245,.52)
gold = (.40,.58)
epsilon = .04
luma = (.2126,.7152,.0722)
