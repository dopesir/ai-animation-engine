"""python shared/shot_plan_test.py      the scenes of December: rejected ones must fail for the reviewer's reasons, the user's yes must pass."""
import copy
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from shot_plan import faults, lazy, numbers

for text, want in (("worth four and a half billion dollars", [4.5e9]), ("$4.5 BILLION", [4.5e9]), ("Twenty sixteen. Over two thousand transfers.", [2016, 2000]),
                   ("Over a hundred nineteen thousand bitcoin", [119000]), ("119,000 BTC", [119000]), ("2,000+", [2000]), ("$500", [500]), ("nineteen eighty four", [1984]),
                   ("twenty five people", [25]), ("These two sat there", [2]), ("He paid $1.2 million in 2019", [1.2e6, 2019]), ("no number", [])):
    assert numbers(text) == want, (text, numbers(text), want)
assert lazy("he talks to the camera") and lazy("Walter stands and looks at us") and not lazy("Slick rips the card out of Walter's hand") and not lazy("she pushes him off the cliff")

STORY = dict(want="keep the stolen coins", obstacle="police follow every coin", turn="the coins are gone", feeling="glad about their fall", end="they fall on the bare floor")
LINES = [dict(who="walter", start=.32, end=1.23, text="True story."), dict(who="walter", start=1.62, end=5.36, text="These two sat on stolen bitcoin worth four and a half billion dollars."),
         dict(who="walter", start=5.62, end=6.97, text="And she made rap videos.")]
# 26 Dec, round 1: rejected
OLD = dict(format="short", story=STORY, first_picture="two thieves on a mountain of coins", lines=LINES, shots=[
    {"from": 0, "to": 1.47, "place": "room", "size": "wide", "people": ["walter", "he", "she"], "does": "Walter talks to us", "shows": "$500", "sound": ""},
    {"from": 1.47, "to": 5.47, "place": "room", "size": "wide", "people": ["walter", "he", "she"], "does": "they sit and look", "shows": "$500", "sound": "coins"},
    {"from": 5.47, "to": 7.47, "place": "room", "size": "wide", "people": ["walter", "he", "she"], "does": "she stands there holding a brush", "sound": "beat"}])
bad = " | ".join(faults(OLD))
for piece in ("only talking", "without anything new", "$500", "4,500,000,000 is said but never", "same people, same size", "no sound", "first one again"):
    assert piece in bad, (piece, bad)
# the version he said yes to (room_3d/examples/acting_rap.py)
GOOD = dict(format="short", story=STORY, first_picture="two thieves drop onto a mountain of coins, coins fly", lines=LINES, shots=[
    {"from": 0, "to": 1.47, "place": "room", "size": "medium", "people": ["walter"], "does": "Walter cuts the red thread, the curtain drops", "touches": "scissors and thread", "sound": "snip"},
    {"from": 1.47, "to": 2.51, "place": "room", "size": "full", "people": ["he", "she"], "does": "both drop on the coins and pat them", "reacts": "coins jump away under them", "touches": "hands and coins", "sound": "coins crash"},
    {"from": 2.51, "to": 3.90, "place": "room", "size": "close", "people": ["he", "she"], "does": "they hug one giant bitcoin", "reacts": "eyes dart left and right", "touches": "both hold the coin", "sound": "metal hum"},
    {"from": 3.90, "to": 5.47, "place": "room", "size": "wide", "people": ["walter", "he", "she"], "does": "a price tag crashes down from above", "reacts": "both duck, coins rain", "shows": "$4.5 BILLION", "sound": "rope and thump"},
    {"from": 5.47, "to": 7.47, "place": "room", "size": "medium", "people": ["he", "she"], "does": "she raps into a hairbrush, he films her", "reacts": "Walter slaps his own forehead", "beats": [6.3, 7.0], "touches": "hand and brush", "sound": "beat"}])
assert faults(GOOD) == [], faults(GOOD)


def broken(what, change):
    p = copy.deepcopy(GOOD)
    change(p)
    r = " | ".join(faults(p))
    assert what in r, (what, r)


broken("changed sides", lambda p: p["shots"][3].update(people=["walter", "she", "he"]))
broken("must begin where", lambda p: p["shots"][2].update({"from": 2.9}))
broken("pass after the last word", lambda p: p["shots"][4].update(to=9.5, beats=[6.3, 7, 8, 9]))
broken("stands in the picture, but", lambda p: p["shots"][3].update(shows="$500"))
broken("no close shot", lambda p: (p["shots"][2].update(size="detail"), p["shots"][4].update(to=8.1, beats=[6.3, 7])))
broken("does the same as shot 2", lambda p: p["shots"][3].update(does="Both drop on the coins, and pat them"))
broken('"turn" is missing', lambda p: p["story"].pop("turn"))
broken("ALREADY happening", lambda p: p.update(first_picture="a room"))
broken("too short", lambda p: (p["shots"][1].update(to=1.7), p["shots"][2].update({"from": 1.7})))
broken("only talking", lambda p: p["shots"][4].update(does="she speaks and smiles at him"))
print("PASS shot_plan: rejected scene fails for the reviewer's reasons, approved scene passes, 10 broken plans refused")
