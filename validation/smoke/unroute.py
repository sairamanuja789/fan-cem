"""Remove every track and via from a board. Run with the system Python (KiCad's pcbnew)."""
import sys

import pcbnew

board = pcbnew.LoadBoard(sys.argv[1])
for item in list(board.GetTracks()):
    board.Delete(item)
board.Save(sys.argv[2])
