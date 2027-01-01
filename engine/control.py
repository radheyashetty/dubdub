"""Replay the initial selection rule on all eight days with the same fixed local reader."""
from .edition import ROOT, TRAIN, FINAL, Reader, round_play, read, save


def control(reader, root=ROOT):
    comparison = []
    for i, day in enumerate(TRAIN+FINAL, 1):
        name = f"control-{i}"
        row = round_play(day, name, 1, reader, root)
        ref = f"train-{i}" if i <= len(TRAIN) else f"final-{i-len(TRAIN)}"
        actual = read(root / (ref+".json"))
        frozen = read(root / (name+".json"))
        identical = actual["words"] == frozen["words"]
        if identical and actual["plays"] != frozen["plays"]:
            raise ValueError("The fixed player failed to reproduce identical plays")
        comparison.append(dict(**row, same_grid=identical, paired_with=ref))
        save(root/"baseline.json", comparison)


if __name__ == "__main__":
    control(Reader())
