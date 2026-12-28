"""The in-game shots of .shots/check_flags_ny.gd side by side, classic | ny, one board a row:
.shots/flags_ny/game_sheet.png.

    PYTHON -I tools/comfyui/flags/game_sheet.py
"""
import os

import cv2
import numpy as np

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
GAME = os.path.join(ROOT, ".shots", "flags_ny", "game")
ORDER = ["bar", "treaty_offer", "treaty_note", "news_board", "treaty_board", "treaty_board_n",
         "treaty_board_x", "port_card", "fleet_card", "object_panel", "harbor_fleet", "kontor",
         "kontor_n", "kontor_x"]
WIDTH = 1500  # the sheet's width; each pair is scaled to fit
GAP = 10


def main():
    rows = []
    for name in ORDER:
        pair = [cv2.imread(os.path.join(GAME, "%s-%s.png" % (name, look))) for look in ("classic", "ny")]
        if any(p is None for p in pair):
            continue
        h = max(p.shape[0] for p in pair)
        pair = [np.pad(p, ((0, h - p.shape[0]), (0, 0), (0, 0)), constant_values=40) for p in pair]
        row = np.hstack([pair[0], np.full((h, GAP, 3), 40, np.uint8), pair[1]])
        k = min(1.0, (WIDTH - 2 * GAP) / row.shape[1])
        row = cv2.resize(row, (int(row.shape[1] * k), int(row.shape[0] * k)), interpolation=cv2.INTER_AREA)
        label = np.full((22, row.shape[1], 3), 40, np.uint8)
        cv2.putText(label, name + "   classic | ny", (2, 16), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (220, 220, 220), 1, cv2.LINE_AA)
        rows.append(np.vstack([label, row]))
    w = max(r.shape[1] for r in rows)
    sheet = np.vstack([np.pad(r, ((0, GAP), (0, w - r.shape[1]), (0, 0)), constant_values=40) for r in rows])
    cv2.imwrite(os.path.join(ROOT, ".shots", "flags_ny", "game_sheet.png"), sheet)


if __name__ == "__main__":
    main()
