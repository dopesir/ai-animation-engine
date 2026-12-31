"""Nineteen people, ready to act. Each one is known by the shadow alone. Take one, or copy one and change the numbers for YOUR story (then: make.py cast FOLDER).

    from crowd import CROWD             CROWD["king"] = (face, body)      B.person("King", *CROWD["king"])
Rules for a person people remember: ONE big shape (long, round, square), ONE thing on the head (hair, hat), ONE strong colour that nobody else in the scene has, brows that say the character.
"""
import bodies as B
import people as P

J = B.JACKET
F = lambda **k: {**P.BASE, **k}
C = lambda **k: {**J, "check": None, "wrap": None, "patch": None, **k}

CROWD = {
    "customer": (P.LANKY, B.JACKET),
    "granny": (P.GRANNY, B.SHAWL),
    "king": (F(skin="#d9a07c", blush="#c8563c", w=1.14, l=1.0, jaw=1.15, fat=1.0, nose=.044, nose_w=1.6, brow=1.7, brow_tilt=.35, hair="short", hair_a="#d9d2c6", hair_b="#f1ece0", brow_c="#cfc7ba", moustache=1.1, beard=.95, iris="#3f6a86", lid=.34, hat=dict(kind="crown")),
             C(w=1.16, belly=1.1, h=.96, top="#8c2338", collar="#efe4cc", under="#e9d3a0", cuff="#efe4cc", low=-.20, trousers="#4a2130", button="#e3b54f")),
    "thief": (F(skin="#b9855c", blush="#a85c3e", w=.90, l=1.02, jaw=.72, chin=.9, fat=.25, nose=.040, nose_w=.85, hook=.1, brow=1.3, brow_tilt=.45, ear=1.35, neck=.75, age=.05, mouth=1.1, hair="spikes", hair_a="#1c1a22", hair_b="#3a3546", brow_c="#17151c", iris="#3f7a58", lid=.24),
              dict(kind="knit", w=.80, belly=.0, h=.90, top="#23262f", bands=("#e6dcc2", .040, .42), under="#23262f", trousers="#2a2f3e", shoes="#17151a", button="#888888", wrap=("#2f6a5c", "#1f4a42", "#6fae92"), ends=False)),
    "watchmaker": (F(skin="#dba583", blush="#c96a4a", w=.98, l=1.08, jaw=.85, fat=.35, nose=.050, nose_w=1.35, hook=.6, brow=1.7, brow_tilt=-.25, ear=1.25, age=1.0, hair="wild", hair_a="#cfc9bd", hair_b="#efeadd", brow_c="#d6d0c4", moustache=1.15, iris="#54718a", lid=.34, glasses="#b8903e"),
                   C(w=.96, belly=.55, h=.96, top="#4a2f3f", collar="#4a2f3f", under="#efe6d0", sleeve="#e9dec4", cuff="#e9dec4", trousers="#3b3a42", tie="#b0452a", button="#d6ab55")),
    "lady": (F(skin="#e2b18f", blush="#d07458", lip="#a8323a", w=.90, l=1.02, jaw=.72, chin=.9, fat=.35, nose=.034, nose_w=.85, hook=.05, brow=.85, brow_tilt=-.1, eye=.0315, neck=.74, age=.0, hair="bob", hair_a="#3a1712", hair_b="#7a2f1e", brow_c="#3a1a14", iris="#3f7a5a", lid=.26, mouth=.9, earring="#e6d9b8"),
             C(w=.84, belly=.05, h=1.0, top="#1f5a4a", collar="#143d33", under="#efe3cc", skirt=True, trousers="#1c3d36", shoes="#4a1f1a", button="#e6d9b8")),
    "chef": (F(skin="#dda27f", blush="#d0583c", w=1.18, l=1.0, jaw=1.35, chin=1.2, fat=1.1, nose=.042, nose_w=1.7, brow=2.1, brow_tilt=.5, ear=.95, neck=1.3, age=.35, hair="bald", hair_a="#1d1614", hair_b="#3b2a22", brow_c="#1d1614", moustache=1.45, iris="#4a2f1a", lid=.30, hat=dict(kind="chef", colour="#f3eee2")),
             C(w=1.24, belly=1.15, h=1.0, top="#efe9dc", collar="#dcd4c2", under="#efe9dc", apron="#d8d0be", trousers="#3a3f4a", button="#2b2b30", wrap=("#c23a2c", "#c23a2c", "#c23a2c"), ends=False)),
    "inspector": (F(skin="#e0b394", blush="#c98468", w=.80, l=1.28, jaw=.62, chin=1.0, fat=.0, hollow=.5, nose=.058, nose_w=.78, hook=.5, brow=1.0, brow_tilt=.5, ear=1.05, neck=.68, age=.6, mouth=.8, hair="short", hair_a="#20242c", hair_b="#3c4452", brow_c="#20242c", iris="#4c6674", lid=.42, glasses="#22262e"),
                  C(w=.82, belly=.0, h=1.12, top="#5b6470", collar="#444c57", under="#f0ebdd", trousers="#444c57", tie="#2f6f9a", button="#23272e")),
    "officer": (F(skin="#c48f66", blush="#a8603f", w=1.10, l=1.06, jaw=1.22, chin=1.45, fat=.25, bone=1.2, nose=.046, nose_w=1.2, hook=.35, brow=2.0, brow_tilt=.55, ear=.95, neck=1.35, age=.65, hair="short", hair_a="#5d5a58", hair_b="#8b8784", brow_c="#3b3836", moustache=1.0, iris="#3f4c5a", lid=.40, hat=dict(kind="officer", colour="#3d4a36", band="#28311f")),
                C(w=1.18, belly=.35, h=1.08, top="#4c5a3e", collar="#36422b", under="#e2d8b8", cuff="#36422b", trousers="#36422b", tie="#23281c", button="#e0b24e")),
    "captain": (F(skin="#d79a74", blush="#c65a3c", w=1.06, l=.98, jaw=1.1, fat=.7, nose=.044, nose_w=1.5, brow=1.9, brow_tilt=.2, age=.8, hair="short", hair_a="#e6e0d4", hair_b="#f6f2e8", brow_c="#e2dccf", moustache=1.0, beard=.75, iris="#2f6a92", lid=.30, hat=dict(kind="captain", colour="#f1ebdc", band="#1c2b4a")),
                C(w=1.06, belly=.7, h=.98, top="#20345c", collar="#182744", under="#f1ebdc", trousers="#f1ebdc", shoes="#1a1a1f", button="#e8b84e", wood="#e2b078", joint="#b27a42")),
    "sailor": (F(skin="#e3ab80", blush="#dd6f4c", w=1.0, l=.90, jaw=.92, chin=.75, fat=.85, nose=.026, nose_w=1.2, hook=.0, brow=1.05, brow_tilt=-.35, eye=.0325, ear=1.35, age=.0, hair="spikes", hair_a="#b5662a", hair_b="#dd8f3e", brow_c="#8f4c1c", iris="#4f7f3f", lid=.14, hat=dict(kind="beret", colour="#c23b2e")),
               dict(kind="knit", w=.90, belly=.25, h=.86, top="#f1ebdc", bands=("#2f5f9a", .044, .42), under="#f1ebdc", trousers="#2f5f9a", shoes="#7a4a26", button="#e8b84e", wood="#e2b078", joint="#b27a42")),
    "tenant": (F(skin="#8f5b3a", blush="#7d3f2a", lip="#7a4234", w=.94, l=1.02, jaw=.85, fat=.35, nose=.034, nose_w=1.25, hook=.05, brow=1.3, brow_tilt=-.2, ear=1.1, age=.0, hair="curls", hair_a="#15110f", hair_b="#33241c", iris="#4a2c16", lid=.22, brow_c="#17110e"),
               dict(kind="knit", w=.92, belly=.15, h=1.0, top="#e08a2c", under="#c9741f", trousers="#38506e", shoes="#e9e2d2", button="#e9e2d2")),
    "landlord": (F(skin="#d9a884", blush="#c65f48", w=1.10, l=.94, jaw=1.2, fat=1.1, nose=.034, nose_w=1.5, brow=1.2, brow_tilt=.6, age=.6, hair="wild", hair_a="#4b4340", hair_b="#6b5f58", brow_c="#3b3431", moustache=.7, iris="#5a4a30", lid=.40, glasses="#3b2a20"),
                 C(w=1.12, belly=1.05, h=.94, top="#5a3a6a", collar="#432a50", under="#efe6d0", trousers="#432a50", tie="#d8a13a", button="#d8a13a")),
    "scientist": (F(skin="#7d4e34", blush="#6b3526", lip="#7a3a30", w=.92, l=1.06, jaw=.76, fat=.3, nose=.036, nose_w=1.15, hook=.1, brow=1.15, brow_tilt=-.05, eye=.0315, neck=.76, age=.12, hair="curls", hair_a="#1a1210", hair_b="#4a2c22", brow_c="#1c1411", iris="#5a3418", lid=.20, glasses="#c8452f", earring="#e3b54f"),
                  C(w=.86, belly=.1, h=1.04, top="#ece8dd", collar="#dad5c6", under="#2f8f8a", low=-.24, trousers="#2c3444", button="#c9c2b0", cuff="#dad5c6")),
    "farmer": (F(skin="#a9693f", blush="#8f4629", w=1.0, l=1.06, jaw=1.0, fat=.2, hollow=.35, nose=.050, nose_w=1.35, hook=.4, brow=1.6, brow_tilt=-.35, ear=1.15, age=1.0, hair="short", hair_a="#8b847b", hair_b="#b8b0a4", brow_c="#8f887e", moustache=1.25, iris="#4a3018", lid=.40, hat=dict(kind="straw", colour="#e0b65a", band="#b0402c")),
               C(w=.98, belly=.2, h=1.0, top="#5b7f9c", collar="#4a6b86", under="#e9dcc0", sleeve="#e9dcc0", cuff="#e9dcc0", trousers="#6a5238", button="#e9dcc0", wrap=("#c9482f", "#8f2c1c", "#eab45a"), ends=False)),
    "cityman": (F(skin="#e6b896", blush="#dd8264", w=.92, l=1.10, jaw=.88, fat=.3, nose=.040, nose_w=.9, brow=1.1, brow_tilt=.1, ear=1.0, neck=.85, age=.05, hair="swept", hair_a="#5a3216", hair_b="#94582a", brow_c="#4a2a14", iris="#3f6f9a", lid=.22),
                C(w=.92, belly=.1, h=1.08, top="#c8503c", collar="#9c3a2a", under="#f2ecdc", trousers="#e2d6ba", tie="#23314a", button="#f2ecdc")),
    "keeper": (F(skin="#cf9470", blush="#bf5b3f", w=1.02, l=1.06, jaw=1.0, fat=.25, hollow=.35, nose=.052, nose_w=1.45, hook=.5, brow=1.8, brow_tilt=-.1, age=1.0, hair="short", hair_a="#9a948c", hair_b="#d2ccc2", brow_c="#a9a299", moustache=1.0, beard=1.1, iris="#5c86a0", lid=.36, hat=dict(kind="wool", colour="#2f4a6a", band="#243a55")),
               dict(kind="knit", w=1.04, belly=.4, h=1.0, top="#d8cbae", under="#d8cbae", trousers="#3a4250", shoes="#2a211a", button="#d8cbae")),
    "driver": (F(skin="#b77a4e", blush="#a8553a", w=1.06, l=.96, jaw=1.1, chin=.9, fat=.7, nose=.046, nose_w=1.6, hook=.1, brow=1.9, brow_tilt=-.45, ear=1.3, age=.15, hair="curls", hair_a="#1b1614", hair_b="#3d2c22", brow_c="#1b1513", moustache=.95, iris="#4a2f1a", lid=.34, hat=dict(kind="cap", colour="#c9352a", band="#8f211b")),
               C(w=.96, belly=.25, h=.92, top="#f0e4c8", collar="#c9352a", under="#c9352a", trousers="#2a2f3e", shoes="#e9e2d2", button="#c9352a")),
    "girl": (F(skin="#d9a07a", blush="#d86f52", lip="#b5473f", w=.92, l=.92, jaw=.78, chin=.75, fat=.6, nose=.028, nose_w=1.0, hook=.0, brow=1.05, brow_tilt=-.15, eye=.0335, neck=.72, age=.0, hair="bun", hair_a="#1d1520", hair_b="#4a3350", brow_c="#231a26", iris="#6a4526", lid=.16, earring="#ffd23c"),
             C(w=.86, belly=.05, h=.94, top="#f2b632", collar="#d9962a", under="#2f6f8a", trousers="#33406a", shoes="#c9352a", button="#fff3d0")),
}
