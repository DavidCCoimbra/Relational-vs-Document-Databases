"""Abstract bases: the code their subclasses share.

What: `NearbyQueryBase`, the circle on the map that R9 and R10 search in.
Why: both queries check the radius and give it in metres and in radians the same way; each
subclass only checks its own counts.
"""
