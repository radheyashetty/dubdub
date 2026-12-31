"""Rebuild the public practice puzzle from original fictional clues."""
import json
from pathlib import Path
from .grid import layouts

CLUES = {
    "PIANO": "Instrument with 88 keys at the jazz festival",
    "ORBIT": "Path of the new weather satellite around Earth",
    "COACH": "Team leader drawing up plays on the sidelines",
    "FINAL": "Last match of the tournament",
    "OPERA": "Drama sung on the newly reopened stage",
    "SCORE": "Music written for the city’s new film",
    "TIGER": "Striped big cat spotted in the reserve",
    "ROBOT": "Machine sorting parcels at the new depot",
    "GOAL": "What the striker put past the keeper",
    "STORM": "Rough weather that grounded flights",
    "SOLAR": "Powered by sunlight, like the new buses",
    "RADIO": "Medium for the mayor’s FM broadcast",
    "COURT": "Where a tennis match or a trial takes place",
    "GOLD": "Metal awarded to the champion",
    "CAST": "All the actors in the new comedy",
    "RACE": "Contest won by a sprinter",
    "MOON": "Earth’s natural satellite, target of the lander",
    "DRUM": "Percussion instrument played with sticks",
    "BAND": "Group of musicians headlining the fair",
    "VOTE": "Ballot cast in the local election",
}


def build():
    bank = {word: {"clue": clue} for word, clue in CLUES.items()}
    grids = layouts(bank, limit=40)
    def quality(g):
        rows = g["grid"]
        edges = [rows[0], rows[-1], *(col for col in list(zip(*rows))[::8])]
        return (sum(len(set(e)-{"#"}) > 0 for e in edges),
                sum(len(w["answer"]) for w in g["words"]))
    return max(grids, key=quality)


if __name__ == "__main__":
    Path("docs/puzzle.js").write_text("const puzzle = " + json.dumps(build(), indent=2)
                                      + ";\n", encoding="utf-8")
