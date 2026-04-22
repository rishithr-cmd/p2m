# Example input: BM-B-112 flange

DESCRIPTION = """
Title: Reference Flange
Drawing No: BM-B-112
Scale: 1:1
Standard: ISO 2768-m
Projection: Third Angle

A standard BM-B-112 industrial flange. It features a main circular body with a central bore.
There are multiple evenly spaced bolt holes around the perimeter.
The flange is used for high-pressure pipe connections.
"""

MEASUREMENTS = """
Outer Diameter        | Ø250 mm  | ±0.5      | Yes
Inner Bore            | Ø100 mm  | ±0.1      | Yes
Thickness             | 25 mm    | ±0.2      | —
Bolt Hole Diameter    | Ø20 mm   | ±0.1      | Yes
Bolt Hole Count       | 8        | N/A       | Yes
Pitch Circle Diameter | Ø210 mm  | ±0.2      | Yes
Bottom Profile Radius | R70 REF  | Reference | —
Chamfer on Boss       | CH 5 mm  | ±0.2      | —
"""

if __name__ == "__main__":
    import sys
    import os
    # Add parent directory to path to allow importing parser
    sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    from parser import parse_component
    result = parse_component(DESCRIPTION, MEASUREMENTS)
    print(result.model_dump_json(indent=2))
