
A command shows links between passages: `python3 links.py docs/$FILE:$LINE` prints the passage at that line, the places it
depends on and the places that depend on it, each with its file, line and text. It takes any file of `docs/` and any line.
AI readers made the links. Some can be wrong or missing. Only some passages were read for what they depend on, so a missing
link does not mean that there is no connection.
